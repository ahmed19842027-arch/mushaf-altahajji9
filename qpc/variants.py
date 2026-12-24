"""For chosen words: the digital word (exact colours) and every fitting variant numbered, to pick the right one."""
import sys
sys.path.insert(0, '/home/claude/qpc'); sys.path.insert(0, '/home/claude/color')
import qcolor as QC, mushafpages as M, svgpage as S
locs = sys.argv[1].split(','); outp = sys.argv[2]
css = ''.join(f'.k-{k}{{fill:{c}}}' for k, c in S.COL.items())
rows = []; S.PATHS.clear(); S.IDS.clear()
for loc in locs:
    sid, a, i = map(int, loc.split(':')); txt = M.words_of(sid)[a][i - 1]
    p = next(pp for pp in M.pages_of(sid) for l in M.load(pp) for w in l.get('words', []) if w['location'] == loc)
    w = next(w for l in M.load(p) for w in l.get('words', []) if w['location'] == loc)
    f, gs, cm, up = QC.qfont(f'/home/claude/qpc/fonts/QPC2/p{p:03d}.woff2'); qp = QC.ppath(gs, cm[ord(w['qpcV2'][0])]); qb = QC.bounds(qp)
    g, adv = S.shape(txt, S.tag_al(txt, S.char_kinds(txt))); sc = 2500 / S.UPEM
    dg = ''.join(f'<use href="#{S.gpath(n)}" transform="translate({x*sc:.0f},{-y*sc:.0f}) scale({sc:.3f},{-sc:.3f})" class="k-{(k or "short").split(" ")[0]}"/>' for n, x, y, k, parts, a_ in g)
    ks = S.tag_al(txt, S.char_kinds(txt))
    spans = ''.join(f'<span style="color:{S.COL.get(k.split(" ")[0],"#888")}">{c}</span>' for c, k in zip(txt, ks))
    legend = ' '.join(f'<span style="color:{S.COL.get(k.split(" ")[0],"#888")}">{c}</span>' for c, k in zip(txt, ks) if '\u0621' <= c <= '\u064a' or c == '\u0671')
    cells = [f'<div class="c"><b>{loc}</b><div class="t">{spans}</div><div class="t2">{legend}</div></div>']
    for vi, kw in enumerate(QC.VARIANTS):
        try: out = QC.color_word2(txt, qp, **kw)
        except Exception as e: continue
        pr = ''.join(f'<path class="k-{k.split(" ")[0]}" d="{QC.svgd(pp)}"/>' for k, pp in out.items())
        ticks = ''.join(f'<line x1="{x}" x2="{x}" y1="{-qb[1]+60}" y2="{-qb[1]+260}" stroke="#888" stroke-width="20"/><text x="{x}" y="{-qb[1]+600}" font-size="300" text-anchor="middle" fill="#444">{x//100}</text>' for x in range(0, int(qb[2]) + 1, 250)) if vi == 0 else ''
        cells.append(f'<div class="c"><b>{vi}</b><svg viewBox="{qb[0]-100} {-qb[3]-100} {qb[2]-qb[0]+200} {qb[3]-qb[1]+(800 if vi == 0 else 200)}" height="{140 if vi == 0 else 110}"><g transform="scale(1,-1)">{pr}</g>{ticks}</svg></div>')
    rows.append('<div class="r">' + ''.join(cells) + '</div>')
html = f'<html><body style="margin:0;background:#fff;font-family:sans-serif"><style>{css}.r{{display:flex;border-bottom:1px solid #ccc}}.c{{display:flex;flex-direction:column;align-items:center;width:150px;padding:3px}}.c svg{{max-width:146px}}.t{{font-family:DejaVu Sans,sans-serif;font-size:44px;direction:rtl}}.t2{{font-family:DejaVu Sans;font-size:22px;direction:rtl}}</style><svg width="0" height="0" style="position:absolute">{S.defs()}</svg>{"".join(rows)}</body></html>'
open('/tmp/var.html', 'w').write(html)
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={'width': 1360, 'height': 400}); pg.goto('file:///tmp/var.html'); pg.wait_for_timeout(500); pg.screenshot(path=outp, full_page=True)
