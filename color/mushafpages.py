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
        pn = ar(p - 580 if p >= 582 else p);  # juz Amma: the page numbers of the author's mushaf (2–24)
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
