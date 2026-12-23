"""s/{sid}.svg بصور صفحات مصحف التهجي: الصورة كما هي، وفوق كل كلمة منطقة شفافة للضغط والإضاءة."""
import json, sys
sys.path.insert(0, '/home/claude/color')
import mushafpages as M
from svgpage import char_kinds
W, H = 1313, 2080
IMG = {582: 'pg/2.webp', 583: 'pg/3.webp'}
res = json.load(open('/tmp/mp/boxes.json'))

def surah(sid):
    pages = M.pages_of(sid); out = []
    for i, p in enumerate(pages):
        y0 = i * H
        out.append(f'<g class="pgx" data-p="{p}" data-y="{y0}" data-h="{H}"><image href="{IMG[p]}" x="0" y="{y0}" width="{W}" height="{H}"/>')
        for b in res[str(p)]:
            ks = ' '.join(sorted({k for k in char_kinds(b['w']) if k and k != 'waqf'}))
            out.append(f'<g class="wd" data-w="{b["w"]}" data-k="{b["k"]}" data-ks="{ks}" data-img="{IMG[p]}"><rect x="{b["x"]:.0f}" y="{y0 + b["y"] + 6:.0f}" width="{b["w_"]:.0f}" height="{b["h"] - 10:.0f}" rx="10" fill="transparent"/></g>')
        out.append('</g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" class="imgp" viewBox="0 0 {W} {H*len(pages)}" role="img" aria-label="سورة {M.NAMES[sid]}"><g transform="translate(0,0)">{"".join(out)}</g></svg>'

open('/home/claude/app/s/78.svg', 'w').write(surah(78))
print('ok', M.pages_of(78))
