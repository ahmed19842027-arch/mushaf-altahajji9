import re
"""صفحات المصحف بترتيب مصحف المدينة (طبعة ١٤٢١، QPC2) سطرًا بسطر: ١٥ سطرًا لكل صفحة،
بنفس كلمات كل سطر، بالخط العثماني لمجمع الملك فهد، ملوّنة بألوان مصحف التهجي.
لكل سورة ملف s/{sid}.svg فيه الصفحات التي تقع فيها السورة كاملة."""
import json, sys, re
sys.path.insert(0, '/home/claude/color')
import svgpage as S
from svgpage import shape, char_kinds, tag_al, _run, ar, gpath, ORDER, MARK_RATIO, clip, UPEM, COL

LAY = '/home/claude/layout/QPC2/page-{:03d}.json'
q = json.load(open('/home/claude/q/package/dist/quran.json'))
SIZE = 44; LH = SIZE * 2.05; SPACE = 0.24 * SIZE; MW = SIZE * 1.1
SNIMG = {1} | set(range(78, 115))
UNAMES = {67:'سُورَةُ ٱلۡمُلۡكِ',68:'سُورَةُ ٱلۡقَلَمِ',69:'سُورَةُ ٱلۡحَآقَّةِ',70:'سُورَةُ ٱلۡمَعَارِجِ',71:'سُورَةُ نُوحٍ',72:'سُورَةُ ٱلۡجِنِّ',73:'سُورَةُ ٱلۡمُزَّمِّلِ',74:'سُورَةُ ٱلۡمُدَّثِّرِ',75:'سُورَةُ ٱلۡقِيَٰمَةِ',76:'سُورَةُ ٱلۡإِنسَانِ',77:'سُورَةُ ٱلۡمُرۡسَلَاتِ'}
NAMES = {s['id']: s['name'] for s in q}
DIG = re.compile('[\u0660-\u0669]+$')
WAQF = re.compile('[\u06d6-\u06dc\u06de\u06e9]+')


def words_of(sid):
    return {v['id']: [w for w in v['text'].split() if not WAQF.fullmatch(w)] for v in q[sid-1]['verses']}


from functools import lru_cache
@lru_cache(None)
def load(p):
    return json.load(open(LAY.format(p)))['lines']


def pages_of(sid):
    out = []
    for p in range(1, 605):
        for l in load(p):
            if (l['type'] == 'surah-header' and int(l['surah']) == sid) or any(w['location'].startswith(f'{sid}:') for w in l.get('words', [])):
                out.append(p); break
        if out and p > out[-1]: break
    return out


S_CACHE = {}
def item(loc):
    """('w', glyphs, width, text, key, end_of_verse_number or None)"""
    sid, a, i = map(int, loc.split(':'))
    W = S_CACHE.setdefault(sid, words_of(sid))
    w = W[a][i-1]
    g, adv = shape(w, tag_al(w, char_kinds(w)))
    end = a if i == len(W[a]) else None
    return ['w', g, adv * SIZE / UPEM, w, loc, end]


def draw_word(out, it, x, y):
    s = SIZE / UPEM; w = it[2]
    out.append(f'<g class="wd" data-w="{it[3]}" data-k="{it[4]}"><rect x="{x:.1f}" y="{y - SIZE*1.35:.1f}" width="{w:.1f}" height="{LH*0.92:.1f}" fill="transparent"/>')
    for name, gx, gy, k, parts, gadv in it[1]:
        tr = f'translate({x + gx*s:.1f},{y - gy*s:.1f}) scale({s:.4f},{-s:.4f})'
        if parts:
            ox = x + gx*s; aw = gadv*s
            for a, b, kk in parts:
                lo = ox + aw*(1-b) if b < 1 else ox - 2*SIZE
                hi = ox + aw*(1-a) if a > 0 else ox + aw + 2*SIZE
                cid = clip(lo, hi, y - 3*SIZE, 5*SIZE)
                out.append(f'<g clip-path="url(#{cid})"><use href="#{gpath(name)}" transform="{tr}" class="k-{kk}"/></g>')
            continue
        cls = f' class="k-{k}"' if k and k != 'waqf' else ' fill="#231f20"'
        out.append(f'<use href="#{gpath(name)}" transform="{tr}"{cls}/>')
    out.append('</g>')


def draw_mark(out, n, x, y):
    s = SIZE / UPEM; mh = MW * MARK_RATIO; cx = x + MW / 2; cy = y - SIZE * 0.32
    out.append(f'<g class="ay" data-ay="{n}"><use href="#ayahmark" x="{x:.1f}" y="{cy - mh/2:.1f}" width="{MW:.1f}" height="{mh:.1f}"/>')
    gl = sorted(_run(ar(n), {'liga': False}), key=lambda t: t[0].cluster); ds = s * 1.05
    tw = sum(p.x_advance for _, p in gl) * ds; dx = cx - tw / 2
    for info, pos in gl:
        out.append(f'<use href="#{gpath(ORDER[info.codepoint])}" transform="translate({dx + pos.x_offset*ds:.1f},{cy + SIZE*0.2:.1f}) scale({ds:.4f},{-ds:.4f})" fill="#231f20"/>')
        dx += pos.x_advance * ds
    out.append('</g>')


def line_items(l):
    its = []
    for w in l['words']:
        a = int(w['location'].split(':')[1])
        if DIG.fullmatch(w['word']): its.append(['ay', a, MW]); continue
        its.append(item(w['location']))
        if DIG.search(w['word']): its.append(['ay', a, MW])
    return its


def natural(its):
    return sum(it[2] for it in its) + SPACE * (len(its) - 1)


def draw_line(out, its, y, width):
    gaps = len(its) - 1; nat = natural(its)
    if nat < 0.5 * width: gaps = 0  # short closing lines are centred, as in the mushaf
    extra = (width - nat) / gaps if gaps else 0
    x = width if gaps else (width + nat) / 2
    for it in its:
        x -= it[2]
        if it[0] == 'ay': draw_mark(out, it[1], x, y)
        else: draw_word(out, it, x, y)
        x -= SPACE + extra


def draw_header(out, sid, y, width):
    top = y - LH * 0.78; h = LH * 0.86
    out.append(f'<g class="sh" data-s="{sid}"><rect x="{width*0.04:.1f}" y="{top:.1f}" width="{width*0.92:.1f}" height="{h:.1f}" rx="10" fill="#fbf6e6" stroke="#c9a227" stroke-width="3"/>'
               f'<rect x="{width*0.04+6:.1f}" y="{top+6:.1f}" width="{width*0.92-12:.1f}" height="{h-12:.1f}" rx="7" fill="none" stroke="#c9a227" stroke-width="1"/>')
    if sid in SNIMG:
        ih = h * 0.8; iw = ih * 298 / 96
        out.append(f'<image href="img/sn/{sid}.png" x="{(width-iw)/2:.1f}" y="{top + (h-ih)/2:.1f}" width="{iw:.1f}" height="{ih:.1f}"/>')
    else:
        g, adv = shape(UNAMES.get(sid, 'سُورَةُ ' + NAMES[sid])); s = SIZE * 1.0 / UPEM; tw = adv * s
        for n, gx, gy, k, _p, _a in g:
            out.append(f'<use href="#{gpath(n)}" transform="translate({(width-tw)/2 + gx*s:.1f},{y - SIZE*0.12 - gy*s:.1f}) scale({s:.4f},{-s:.4f})" fill="#231f20"/>')
    out.append('</g>')


def draw_basmala(out, y, width):
    ws = q[0]['verses'][0]['text'].split()
    its = []
    for w in ws:
        g, adv = shape(w, tag_al(w, char_kinds(w))); its.append(['b', g, adv * SIZE / UPEM, w])
    x = (width + natural(its)) / 2; s = SIZE / UPEM
    for it in its:
        x -= it[2]
        for name, gx, gy, k, parts, gadv in it[1]:
            tr = f'translate({x + gx*s:.1f},{y - gy*s:.1f}) scale({s:.4f},{-s:.4f})'
            if parts:
                ox = x + gx*s; aw = gadv*s
                for a, b, kk in parts:
                    lo = ox + aw*(1-b) if b < 1 else ox - 2*SIZE
                    hi = ox + aw*(1-a) if a > 0 else ox + aw + 2*SIZE
                    cid = clip(lo, hi, y - 3*SIZE, 5*SIZE)
                    out.append(f'<g clip-path="url(#{cid})"><use href="#{gpath(name)}" transform="{tr}" class="k-{kk}"/></g>')
                continue
            cls = f' class="k-{k}"' if k and k != 'waqf' else ' fill="#231f20"'
            out.append(f'<use href="#{gpath(name)}" transform="{tr}"{cls}/>')
        x -= SPACE


def text_width(pages):
    m = 0
    for p in pages:
        for l in load(p):
            if l['type'] == 'text': m = max(m, natural(line_items(l)))
    return m


PAD = SIZE * 0.5; PGAP = SIZE * 1.6
def surah_file(sid, width):
    S.PATHS.clear(); S.CLIPS.clear(); S.IDS.clear()
    out = []; y0 = 0
    for p in pages_of(sid):
        L = load(p); y = y0
        out.append(f'<g class="pgx" data-p="{p}" data-y="{y0:.1f}" data-h="{15*LH + LH*0.45 + SIZE*1.4:.1f}">')
        for l in L:
            y += LH
            if l['type'] == 'surah-header': draw_header(out, int(l['surah']), y, width)
            elif l['type'] == 'basmala': draw_basmala(out, y, width)
            else: draw_line(out, line_items(l), y, width)
        y += LH * 0.45
        pn = ar(p)  # Madinah mushaf page numbers throughout
        g = sorted(_run(pn, {'liga': False}), key=lambda t: t[0].cluster); ds = SIZE * 0.55 / UPEM
        tw = sum(ps.x_advance for _, ps in g) * ds; dx = (width - tw) / 2
        for info, ps in g:
            out.append(f'<use href="#{gpath(ORDER[info.codepoint])}" transform="translate({dx:.1f},{y + SIZE*0.85:.1f}) scale({ds:.4f},{-ds:.4f})" fill="#8a7a4a"/>'); dx += ps.x_advance * ds
        out.append('</g>')
        y0 = y + PGAP
    h = y0 - PGAP + SIZE * 1.2
    css = ''.join(f'.k-{k}{{fill:{c}}}' for k, c in COL.items())
    W = width + 2 * PAD
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {h:.0f}" role="img" aria-label="سورة {NAMES[sid]}"><style>{css}.mono .wd use{{fill:#231f20}}</style>{S.defs()}<g transform="translate({PAD:.1f},0)">{"".join(out)}</g></svg>'


def check(sid):
    """every word of the surah appears exactly once in the layout, in order"""
    W = words_of(sid); want = [f'{sid}:{a}:{i+1}' for a in W for i in range(len(W[a]))]
    got = [w['location'] for p in pages_of(sid) for l in load(p) for w in l.get('words', []) if w['location'].startswith(f'{sid}:') and not DIG.fullmatch(w['word'])]
    return want == got, len(want), len(got)


if __name__ == '__main__':
    ids = [int(x) for x in sys.argv[1:]] or [67] + list(range(78, 115))
    allp = sorted({p for s in ids for p in pages_of(s)})
    width = text_width(allp); print('pages', allp[0], '…', allp[-1], 'width', round(width))
    for sid in ids:
        ok = check(sid)
        if not ok[0]: print('MISMATCH', sid, ok); continue
        open(f'/home/claude/app/s/{sid}.svg', 'w').write(surah_file(sid, width))
        print(sid, end=' ', flush=True)
    print()


# ---------------------------------------------------------------------------
# Book-frame pages (approved 24 Dec 2026): each Juz Tabarak page sits in the frame of the author's
# printed mushaf (cut from his Juz Amma pages), with the sura tab, the juz tab, the juz/hizb margin box,
# the decorated sura banner with «ترتيبها / آياتها», the book's verse marker and the Madinah page number.
import json as _json
from fontTools.ttLib import TTFont as _TT
from fontTools.pens.svgPathPen import SVGPathPen as _SP
PW, PH = 1313, 2080                       # the book page
TX0, TX1 = 120, 1193                      # text box (page px)
BASE0, LSTEP = 205, 125.6                 # baseline of line 1 and line step (page px)
_MK = _json.load(open('/home/claude/frame/marker.d.json'))
_DF = _TT('/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf'); _DGS = _DF.getGlyphSet(); _DCM = _DF.getBestCmap()
_DUP = _DF['head'].unitsPerEm; _DP = {}
def digits(out, txt, cx, cy, h, fill='#1f1f1f'):
    """Arabic-Indic digits drawn as paths, centred on (cx, cy), cap height h (page px)"""
    s = h / (_DUP * 0.68); names = [_DCM[ord(c)] for c in txt]
    tw = sum(_DGS[n].width for n in names) * s; x = cx - tw / 2
    for n in names:
        if n not in _DP:
            p = _SP(_DGS); _DGS[n].draw(p); _DP[n] = p.getCommands()
        out.append(f'<path d="{_DP[n]}" transform="translate({x:.1f},{cy + h/2:.1f}) scale({s:.4f},{-s:.4f})" fill="{fill}"/>')
        x += _DGS[n].width * s
def utext(out, txt, cx, cy, h, maxw=None, colored=True):
    """Uthmani text (KFGQPC), coloured by the book rules, centred; h = nominal font size in px"""
    ws = txt.split(); s = h / UPEM; items = []
    for w in ws:
        g, adv = shape(w, tag_al(w, char_kinds(w)) if colored else None); items.append((g, adv * s))
    sp = 0.24 * h; tw = sum(a for _, a in items) + sp * (len(items) - 1)
    if maxw and tw > maxw:
        f = maxw / tw; s *= f; sp *= f; items = [(g, a * f) for g, a in items]; tw = maxw
    x = cx + tw / 2; y = cy + h * 0.28 * (s * UPEM / h)
    for g, aw in items:
        x -= aw
        for name, gx, gy, k, parts, gadv in g:
            k = (k or '').split(' ')[0]
            cls = f' class="k-{k}"' if colored and k and k != 'waqf' else ' fill="#231f20"'
            out.append(f'<use href="#{gpath(name)}" transform="translate({x + gx*s:.1f},{y - gy*s:.1f}) scale({s:.4f},{-s:.4f})"{cls}/>')
        x -= sp
JUZ29 = 'ٱلۡجُزۡءُ ٱلتَّاسِعُ وَٱلۡعِشۡرُونَ'
def ayas_of(sid): return len(q[sid - 1]['verses'])
def draw_banner(out, sid, y, width, s):
    bw, bh = 1116 / s, 138 / s; bx = (width - bw) / 2; by = y - 10 / s - bh / 2
    out.append(f'<g class="sh" data-s="{sid}"><image href="img/bnr.webp" x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}"/>')
    sub = []
    utext(sub, UNAMES.get(sid, 'سُورَةُ ' + NAMES[sid]), 558, 66, 84, maxw=430)
    digits(sub, ar(sid), 980, 94, 22); digits(sub, ar(ayas_of(sid)), 133, 94, 22)
    out.append(f'<g transform="translate({bx:.1f},{by:.1f}) scale({1/s:.5f})">{"".join(sub)}</g></g>')
def framed_file(sid):
    global MARK_RATIO
    S.PATHS.clear(); S.CLIPS.clear(); S.IDS.clear(); _DP.clear()
    MARK_RATIO = 74 / 60
    allp = [p for s2 in range(67, 78) for p in pages_of(s2)]
    width = text_width(sorted(set(allp))); s = (TX1 - TX0) / width
    out = []; pages = pages_of(sid)
    for k, p in enumerate(pages):
        y0 = k * PH; L = load(p)
        first = next(int(w['location'].split(':')[0]) for l in L for w in l.get('words', []))
        hdr = [int(l['surah']) for l in L if l['type'] == 'surah-header']
        top = first if not (L[0]['type'] == 'surah-header') else int(L[0]['surah'])
        out.append(f'<g class="pgx" data-p="{p}" data-y="{y0}" data-h="{PH}"><g transform="translate(0,{y0})">'
                   f'<image href="img/frm.webp" x="0" y="0" width="{PW}" height="{PH}"/>')
        utext(out, UNAMES.get(top, 'سُورَةُ ' + NAMES[top]), 245, 48, 58, maxw=228)       # sura tab
        utext(out, JUZ29, 1063, 48, 58, maxw=236)                                        # juz tab
        mx0, my0, mx1, my1 = (1231, 424, 1296, 507) if p % 2 else (14, 422, 80, 504)      # juz/hizb margin box
        out.append(f'<rect x="{mx0+1}" y="{my0+1}" width="{mx1-mx0-2}" height="{my1-my0-2}" rx="11" fill="#fff" stroke="#1a1a1a" stroke-width="2.6"/>')
        cx = (mx0 + mx1) / 2
        utext(out, 'ٱلۡجُزۡءُ', cx + 9, my0 + 26, 22, maxw=36); digits(out, ar(29), cx - 19, my0 + 26, 11)
        utext(out, 'ٱلۡحِزۡبُ', cx + 9, my0 + 58, 22, maxw=36); digits(out, ar(57 if p < 572 else 58), cx - 19, my0 + 58, 11)
        digits(out, ar(p), 655, 2036, 30)                                                 # page number
        out.append(f'<g transform="translate({TX0},0) scale({s:.5f})">')
        for i, l in enumerate(L):
            y = (BASE0 + LSTEP * i) / s
            if l['type'] == 'surah-header': draw_banner(out, int(l['surah']), y, width, s)
            elif l['type'] == 'basmala': draw_basmala(out, y, width)
            else: draw_line(out, line_items(l), y, width)
        out.append('</g></g></g>')
    css = ''.join(f'.k-{k}{{fill:{c}}}' for k, c in COL.items())
    mk = f'<symbol id="ayahmark" viewBox="0 0 60 74" preserveAspectRatio="none"><path fill="#a8a8a8" d="{_MK["g"]}"/><path fill="#1a1a1a" d="{_MK["b"]}"/></symbol>'
    dfs = S.defs().replace('<defs>', '').replace('</defs>', '')
    dfs = dfs[dfs.index('</symbol>') + 9:]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="frp" viewBox="0 0 {PW} {PH*len(pages)}" role="img" aria-label="سورة {NAMES[sid]}">'
            f'<style>{css}.mono .wd use{{fill:#231f20}}</style><defs>{mk}{dfs}</defs>{"".join(out)}</svg>')


# ---------------------------------------------------------------------------
# Juz Tabarak in the printed Madinah mushaf's own letter shapes (QPC V2 page fonts of the King Fahd Complex),
# as on the author's Juz Amma pages; each word coloured letter by letter (see /home/claude/qpc/qcolor.py).
sys.path.insert(0, '/home/claude/qpc')
QF = '/home/claude/qpc/fonts/QPC2/'
QSP = 560                      # word space in QPC units (2500 per em)
QMINSP = 280                   # the narrowest word space allowed on a justified line
def qpc_words(p):
    import qcolor as QC
    f, gs, cm, up = QC.qfont(QF + f'p{p:03d}.woff2')
    return QC, gs, cm
def qpc_scale():
    """one scale for the whole juz: the widest printed line fills the book's text width"""
    m = 0
    for s2 in range(67, 78):
        for p in pages_of(s2):
            QC, gs, cm = qpc_words(p)
            for l in load(p):
                if l['type'] != 'text': continue
                ws = [c for w in l['words'] for c in w['qpcV2'] if c != ' ']
                # every word keeps at least half a word space from its neighbour, even on the fullest line
                m = max(m, sum(gs[cm[ord(c)]].width for c in ws) + QMINSP * (len(ws) - 1))
    return (TX1 - TX0) / m
QDEF = {}
QCLIP = set()
_NUM = re.compile(r'-?\d+(?:\.\d+)?(?:e-?\d+)?')
def _tight(d):
    # font units (2500 to the em): whole units are finer than any print can show
    d = _NUM.sub(lambda m: str(int(round(float(m.group(0))))), d)
    return re.sub(r' (?=-)', '', d)
def qdef(key, d):
    if key not in QDEF: QDEF[key] = (f'q{len(QDEF)}', _tight(d))
    return QDEF[key][0]
def qpc_line(out, l, p, y, s):
    """draw one printed line at baseline y (page px): words coloured, verse markers in the book's style"""
    QC, gs, cm = qpc_words(p)
    its = []
    for w in l['words']:
        cs = [c for c in w['qpcV2'] if c != ' ']
        loc = w['location']; sid, a, i = map(int, loc.split(':'))
        if DIG.fullmatch(w['word']):
            its.append(('ay', a, gs[cm[ord(cs[-1])]].width)); continue
        if w['word'].startswith('\u06de') and len(cs) > 1:      # rub' al-hizb sign before the word: drawn as printed
            its.append(('hz', None, gs[cm[ord(cs[0])]].width, cm[ord(cs[0])])); cs = cs[1:]
        its.append(('w', loc, gs[cm[ord(cs[0])]].width, cm[ord(cs[0])]))
        # after the word: a pause mark (drawn as printed, in black) and/or the verse number
        for c in cs[1:]:
            if c == cs[-1] and DIG.search(w['word']): its.append(('ay', a, gs[cm[ord(c)]].width))
            else: its.append(('wq', None, gs[cm[ord(c)]].width, cm[ord(c)]))
    nat = sum(it[2] for it in its); gaps = len(its) - 1
    s = min(s, (TX1 - TX0) / (nat + QMINSP * gaps))   # the book's size; a fuller line is set a little smaller so every word keeps its space
    full = (TX1 - TX0) / s
    sp = (full - nat) / gaps if gaps and nat > 0.75 * full else QSP
    x = TX1 / s if sp != QSP else (TX0 + (TX1 - TX0) / 2) / s + (nat + QSP * gaps) / 2
    W = S_CACHE.setdefault('q', {})
    for n_, it in enumerate(its):
        nxt_wq = n_ + 1 < len(its) and its[n_ + 1][0] == 'wq'
        x -= it[2]
        if it[0] in ('hz', 'wq'):
            X = x * s
            gid = qdef((p, it[3], it[0]), QC.svgd(QC.ppath(gs, it[3])))
            out.append(f'<use href="#{gid}" transform="translate({X:.1f},{y:.1f}) scale({s:.5f},{-s:.5f})" fill="#231f20"/>')
            x -= sp; continue
        if it[0] == 'ay':
            mw = it[2] * s; X = x * s; cy = y - 22
            mh = mw * 74 / 60
            out.append(f'<g class="ay" data-ay="{it[1]}"><use href="#ayahmark" x="{X:.1f}" y="{cy - mh/2:.1f}" width="{mw:.1f}" height="{mh:.1f}"/>')
            digits(out, ar(it[1]), X + mw / 2, cy, mh * 0.28)
            out.append('</g>')
        else:
            loc, name = it[1], it[3]; sid, a, i = map(int, loc.split(':'))
            txt = words_of(sid)[a][i - 1]
            qp_ = QC.ppath(gs, name); pieces = QC.color_final(loc, txt, qp_)
            X = x * s; w = it[2] * s
            out.append(f'<g class="wd" data-w="{txt}" data-k="{loc}"><rect x="{X:.1f}" y="{y - 95:.1f}" width="{w:.1f}" height="125" fill="transparent"/>')
            # print quality: each coloured part gets a thin outline of its own colour, clipped to the word's own outline,
            # so neighbouring colours meet with no hairline seam while the letter shapes stay exactly the font's
            cid = qdef((p, name, '*'), QC.svgd(qp_)); QCLIP.add(cid)
            out.append(f'<g transform="translate({X:.1f},{y:.1f}) scale({s:.5f},{-s:.5f})" clip-path="url(#c{cid})">')
            for k, path in pieces.items():
                gid = qdef((p, name, k), QC.svgd(path))
                out.append(f'<use href="#{gid}" class="k-{k}"/>')
            out.append('</g></g>')
        x -= sp
_BSM = None
def qpc_basmala(out, y, s):
    """the basmala exactly as coloured in the author's book (cut from his Juz Amma page)"""
    global _BSM
    import base64
    if _BSM is None: _BSM = base64.b64encode(open('/home/claude/qpc/bsm.png', 'rb').read()).decode()
    out.append(f'<image href="data:image/png;base64,{_BSM}" x="{(PW - 575) / 2:.1f}" y="{y - 13 - 42:.1f}" width="575" height="85"/>')
def qpc_basmala_glyph(out, y, s):
    import qcolor as QC
    f, gs, cm, up = QC.qfont(QF + 'QPC2BSML.ttf')
    names = [cm[0xFB51], cm[0xFB52], cm[0xFB53]]
    import pathops as po
    tot = po.Path(); x = 0
    for n in names:
        x -= gs[n].width; q = QC.ppath(gs, n); q.draw(QC._Shift(tot.getPen(), x, 0))
    words = q_basm = 'بِسۡمِ ٱللَّهِ ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ'.split()
    ks = []
    for j, w in enumerate(words):
        if j: ks.append('short')
        ks += tag_al(w, char_kinds(w))
    pieces = QC.color_word2(' '.join(words), tot, ks=ks)
    sc = 580 / -x; X = (TX0 + TX1) / 2 - x * sc / 2
    for k, path in pieces.items():
        gid = qdef(('bsml', k), QC.svgd(path))
        out.append(f'<use href="#{gid}" transform="translate({X:.1f},{y:.1f}) scale({sc:.5f},{-sc:.5f})" class="k-{k}"/>')
def qpc_file(sid, strokew=0):
    global MARK_RATIO
    S.PATHS.clear(); S.CLIPS.clear(); S.IDS.clear(); _DP.clear(); QDEF.clear(); QCLIP.clear()
    s = 0.0274; width = 1000                 # measured on the author's Juz Amma pages
    out = []; pages = pages_of(sid)
    for k, p in enumerate(pages):
        y0 = k * PH; L = load(p)
        first = next(int(w['location'].split(':')[0]) for l in L for w in l.get('words', []))
        top = first if not (L[0]['type'] == 'surah-header') else int(L[0]['surah'])
        out.append(f'<g class="pgx" data-p="{p}" data-y="{y0}" data-h="{PH}"><g transform="translate(0,{y0})">'
                   f'<image href="img/frm.webp" x="0" y="0" width="{PW}" height="{PH}"/>')
        qpc_name(out, top, 245, 50, 60, 226)
        utext(out, JUZ29, 1063, 48, 58, maxw=236)
        mx0, my0, mx1, my1 = (1231, 424, 1296, 507) if p % 2 else (14, 422, 80, 504)
        out.append(f'<rect x="{mx0+1}" y="{my0+1}" width="{mx1-mx0-2}" height="{my1-my0-2}" rx="11" fill="#fff" stroke="#1a1a1a" stroke-width="2.6"/>')
        cx = (mx0 + mx1) / 2
        utext(out, 'ٱلۡجُزۡءُ', cx + 9, my0 + 26, 22, maxw=36); digits(out, ar(29), cx - 19, my0 + 26, 11)
        utext(out, 'ٱلۡحِزۡبُ', cx + 9, my0 + 58, 22, maxw=36); digits(out, ar(57 if p < 572 else 58), cx - 19, my0 + 58, 11)
        digits(out, ar(p), 655, 2036, 30)
        for i, l in enumerate(L):
            y = BASE0 + LSTEP * i
            if l['type'] == 'surah-header':
                sh = int(l['surah']); bx = (PW - 1116) / 2; by = y - 10 - 69
                out.append(f'<g class="sh" data-s="{sh}"><image href="img/bnr.webp" x="{bx:.1f}" y="{by:.1f}" width="1116" height="138"/>')
                qpc_name(out, sh, bx + 558, by + 66, 108, 460)
                digits(out, ar(sh), bx + 980, by + 94, 22); digits(out, ar(ayas_of(sh)), bx + 133, by + 94, 22); out.append('</g>')
            elif l['type'] == 'basmala': qpc_basmala(out, y, s)
            else: qpc_line(out, l, p, y, s)
        out.append('</g></g>')
    css = ''.join(f'.k-{k}{{fill:{c}}}' for k, c in COL.items())
    if strokew: css += ''.join(f'.qp .k-{k}{{stroke:{c}}}' for k, c in COL.items()) + f'.qp use{{stroke-width:{strokew};stroke-linejoin:round}}'
    mk = f'<symbol id="ayahmark" viewBox="0 0 60 74" preserveAspectRatio="none"><path fill="#a8a8a8" d="{_MK["g"]}"/><path fill="#1a1a1a" d="{_MK["b"]}"/></symbol>'
    dfs = S.defs().replace('<defs>', '').replace('</defs>', ''); dfs = dfs[dfs.index('</symbol>') + 9:]
    qd = ''.join(f'<path id="{i}" d="{d}"/>' for i, d in QDEF.values())
    qd += ''.join(f'<clipPath id="c{i}"><use href="#{i}"/></clipPath>' for i in sorted(QCLIP))
    css += ''.join(f'.qp .k-{k}{{stroke:{c}}}' for k, c in COL.items()) + '.qp .wd use{stroke-width:12;stroke-linejoin:round}'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="frp qp" viewBox="0 0 {PW} {PH*len(pages)}" role="img" aria-label="سورة {NAMES[sid]}">'
            f'<style>{css}.mono .wd use{{fill:#231f20;stroke:#231f20}}</style><defs>{mk}{dfs}{qd}</defs>{"".join(out)}</svg>')
_SNF = None
# hand corrections to the calligraphic sura names (font units of Surahs.ttf)
NAMEBOX = {74: [[1190, 480, 1480, 620, 'short'], [1330, 390, 1460, 510, 'long'], [870, 0, 1120, 125, 'short'], [790, 40, 830, 230, 'qamari']], 75: [[1011, 337, 1175, 548, 'marbuta'], [995, 548, 1159, 707, 'short'], [677, 3, 910, 114, 'short'], [471, 270, 608, 442, 'short'], [476, 448, 762, 577, 'long'], [444, 596, 672, 702, 'short'], [143, 93, 275, 167, 'short'], [362, 250, 442, 640, 'long'], [397, 140, 505, 252, 'long'], [1344, 395, 1460, 511, 'long'], [667, 393, 794, 474, 'short'], [550, 532, 608, 622, 'long'], [439, 252, 492, 331, 'short'], [448, 325, 478, 365, 'short'], [1095, 150, 1165, 320, 'marbuta'], [350, 245, 411, 296, 'short']], 76: [[810, 55, 920, 135, 'qamari'], [950, 500, 1000, 610, 'qamari'], [1095, 470, 1245, 610, 'short'], [1000, 0, 1275, 110, 'short'], [688, 375, 720, 450, 'sakin'], [270, 220, 322, 460, 'long'], [960, 32, 1040, 115, 'sakin'], [935, 480, 1000, 620, 'qamari'], [1282, 411, 1535, 525, 'short'], [1400, 339, 1510, 434, 'long'], [1413, 169, 1560, 295, 'long'], [1368, 7, 1534, 182, 'long'], [1273, 4, 1368, 86, 'long'], [1260, 96, 1368, 348, 'short'], [1245, 105, 1262, 125, 'short'], [500, 535, 565, 625, 'long'], [988, 500, 1006, 532, 'qamari'], [1255, 0, 1292, 80, 'long'], [1255, 150, 1292, 202, 'long'], [1255, 132, 1279, 152, 'long'], [349, 200, 420, 435, 'short'], [912, 118, 928, 144, 'qamari'], [939, 150, 963, 178, 'qamari'], [1365, 188, 1372, 232, 'short'], [345, 385, 352, 403, 'short'], [300, 75, 425, 225, 'long'], [1225, 108, 1248, 128, 'short'], [1262, 88, 1280, 108, 'short']], 77: [[945, 215, 1000, 280, 'qamari'], [1050, 395, 1070, 415, 'sakin'], [625, 250, 645, 290, 'short'], [715, 50, 750, 150, 'sakin'], [160, 425, 205, 495, 'maftuha'], [1138, 110, 1275, 390, 'marbuta'], [1275, 0, 1390, 330, 'short'], [1390, 0, 1560, 290, 'long'], [1302, 400, 1545, 505, 'short'], [1127, 458, 1270, 590, 'short'], [910, 331, 1037, 458, 'sakin'], [928, 300, 982, 480, 'qamari'], [1021, 0, 1275, 93, 'short'], [1413, 320, 1508, 415, 'long'], [1215, 88, 1280, 125, 'short'], [1150, 380, 1260, 455, 'marbuta'], [1035, 115, 1072, 245, 'sakin']], 67: [[470, 560, 590, 720, 'sakin'], [780, 250, 852, 410, 'sakin'], [680, 235, 790, 345, 'sakin'], [735, 585, 850, 725, 'qamari'], [488, 445, 552, 530, 'sakin'], [1350, 380, 1470, 505, 'long'], [495, 280, 556, 410, 'sakin']]}
NAMEBOX[77] = NAMEBOX[77] + [[1535, 165, 1790, 300, 'short'], [1532, 335, 1710, 485, 'short'], [1560, 20, 1765, 142, 'short'], [1408, 325, 1508, 422, 'long'], [984, 389, 1045, 468, 'sakin'], [902, 325, 946, 396, 'sakin'], [810, 160, 900, 272, 'short'], [895, 182, 912, 272, 'short'], [738, 268, 805, 368, 'short'], [945, 215, 1000, 280, 'qamari'], [1050, 395, 1070, 415, 'sakin'], [625, 250, 645, 290, 'short'], [715, 50, 750, 150, 'sakin'], [160, 425, 205, 495, 'maftuha']]   # author's review 25 Dec 2026: lam black to its foot, sin tooth, ra tail, ornament over ta
def qpc_name(out, sid, cx, cy, h, maxw):
    """the sura name in the printed mushaf's own calligraphy (QPC «Surahs» font), coloured letter by letter"""
    global _SNF
    import qcolor as QC, uharfbuzz as hb
    if _SNF is None:
        f, gs, cm, up = QC.qfont('/home/claude/qpc/fonts/Surahs.ttf')
        face = hb.Face(hb.Blob.from_file_path('/home/claude/qpc/fonts/Surahs.ttf')); _SNF = (gs, f.getGlyphOrder(), hb.Font(face), up)
    gs, go, hf, up = _SNF
    buf = hb.Buffer(); buf.add_str('sura%03d' % sid); buf.guess_segment_properties(); hb.shape(hf, buf, {})
    name = go[buf.glyph_infos[-1].codepoint]
    path = QC.ppath(gs, name); b = QC.bounds(path)
    txt = UNAMES.get(sid, 'سُورَةُ ' + NAMES[sid]); ws = txt.split(); ks = []
    for j, w in enumerate(ws):
        if j: ks.append('short')
        ks += tag_al(w, char_kinds(w))
    pieces = QC.color_word2(txt, path, ks=ks)
    if sid in NAMEBOX:
        import seg as SG
        pieces = SG.apply_boxes(path, pieces, NAMEBOX[sid])
    sc = min(h / (b[3] - b[1]), maxw / (b[2] - b[0]))
    X = cx - (b[0] + b[2]) / 2 * sc; Y = cy + (b[1] + b[3]) / 2 * sc
    for k, p in pieces.items():
        gid = qdef(('sn', sid, k), QC.svgd(p))
        out.append(f'<use href="#{gid}" transform="translate({X:.1f},{Y:.1f}) scale({sc:.5f},{-sc:.5f})" class="k-{k}"/>')
