"""Review sheets for one page: every word as coloured by the engine in the digital font (top, exact) and as
coloured on the printed shape (bottom), with a ruler in the printed glyph's units for writing fixes."""
import sys, json
sys.path.insert(0, '/home/claude/qpc'); sys.path.insert(0, '/home/claude/color')
import qcolor as QC, mushafpages as M, svgpage as S
p = int(sys.argv[1]); per = int(sys.argv[2]) if len(sys.argv) > 2 else 18
QC.reload_overrides()
f, gs, cm, up = QC.qfont(f'/home/claude/qpc/fonts/QPC2/p{p:03d}.woff2')
css = ''.join(f'.k-{k}{{fill:{c}}}' for k, c in S.COL.items())
cells = []
S.PATHS.clear(); S.IDS.clear()
for l in M.load(p):
    for w in l.get('words', []):
        if M.DIG.fullmatch(w['word']): continue
        loc = w['location']; sid, a, i = map(int, loc.split(':')); txt = M.words_of(sid)[a][i - 1]
        qp = QC.ppath(gs, cm[ord(w['qpcV2'][0])]); out = QC.apply_overrides(loc, qp, QC.color_word2(txt, qp))
        qb = QC.bounds(qp)
        pr = ''.join(f'<path class="k-{k.split(" ")[0]}" d="{QC.svgd(pp)}"/>' for k, pp in out.items())
        ticks = ''.join(f'<line x1="{x}" x2="{x}" y1="{-qb[1]+80}" y2="{-qb[1]+260}" stroke="#999" stroke-width="12"/><text x="{x}" y="{-qb[1]+520}" font-size="230" text-anchor="middle" fill="#555">{x}</text>' for x in range(0, int(qb[2]) + 1, 500))
        g, adv = S.shape(txt, S.tag_al(txt, S.char_kinds(txt)))
        sc = 2500 / S.UPEM
        dg = ''.join(f'<use href="#{S.gpath(n)}" transform="translate({x*sc:.0f},{-y*sc:.0f}) scale({sc:.3f},{-sc:.3f})" class="k-{(k or "short").split(" ")[0]}"/>' for n, x, y, k, parts, a_ in g)
        cells.append(f'<div class="c"><b>{len(cells)+1}. {loc}</b><svg viewBox="-100 -3200 {adv*sc+200:.0f} 3600" height="70">{dg}</svg>'
                     f'<svg viewBox="{qb[0]-100} {-qb[3]-100} {qb[2]-qb[0]+200} {qb[3]-qb[1]+700}" height="120"><g transform="scale(1,-1)">{pr}</g>{ticks}</svg></div>')
defs = S.defs()
for j in range(0, len(cells), per):
    html = f'<html><body style="margin:0;background:#fff;font-family:sans-serif"><style>{css}.c{{display:inline-flex;flex-direction:column;align-items:center;border:1px solid #ddd;margin:4px;padding:4px;width:300px}}.c svg{{max-width:290px}}</style><svg width="0" height="0" style="position:absolute">{defs}</svg>{"".join(cells[j:j+per])}</body></html>'
    open(f'/tmp/rv{p}_{j//per}.html', 'w').write(html)
print(len(cells), 'words', (len(cells) + per - 1) // per, 'sheets')
