"""صفحات السور الملوّنة للتطبيق: SVG لكل سورة، كل كلمة في <g class="wd"> قابلة للضغط."""
import json, sys, re
sys.path.insert(0, '/home/claude/color')
import svgpage as S
from svgpage import shape, char_kinds, _run, ar, gpath, ORDER, MARK_RATIO, clip, UPEM, COL
q = json.load(open('/home/claude/q/package/dist/quran.json'))
def build(tokens, width, size, lh):
    s = size / UPEM; space = 0.28 * size; items = []
    for t in tokens:
        if t[0] == 'w':
            g, adv = shape(t[1], char_kinds(t[1])); items.append(('w', g, adv * s, t[1], t[2]))
        elif t[0] == 'ay': mw = size * 1.1; items.append(('ay', t[1], mw, mw))
        elif t[0] == 'center':
            ws = [shape(w, char_kinds(w)) for w in t[1].split()]
            items.append(('center', ws, sum(a for _, a in ws) * s + space * (len(ws) - 1)))
    out = []; y = 0; line = []; lw = 0
    def wid(it): return it[3] if it[0] == 'ay' else it[2]
    def flush(justify):
        nonlocal y, line, lw
        if not line: return
        y += lh; gaps = len(line) - 1
        extra = (width - lw - gaps * space) / gaps if (justify and gaps) else 0
        total = lw + gaps * space if not justify else width
        x = width - (0 if justify else (width - total) / 2)
        for it in line:
            w = wid(it); x -= w
            if it[0] == 'ay':
                mw = it[2]; mh = mw * MARK_RATIO; cx = x + mw / 2; cy = y - size * 0.32
                out.append(f'<g class="ay" data-ay="{it[1]}"><use href="#ayahmark" x="{x:.1f}" y="{cy - mh/2:.1f}" width="{mw:.1f}" height="{mh:.1f}"/>')
                gl = sorted(_run(ar(it[1]), {'liga': False}), key=lambda t: t[0].cluster); ds = s * 1.05
                tw = sum(p.x_advance for _, p in gl) * ds; dx = cx - tw / 2
                for info, pos in gl:
                    out.append(f'<use href="#{gpath(ORDER[info.codepoint])}" transform="translate({dx + pos.x_offset*ds:.1f},{cy + size*0.2:.1f}) scale({ds:.4f},{-ds:.4f})" fill="#231f20"/>')
                    dx += pos.x_advance * ds
                out.append('</g>')
            else:
                if len(it) > 3:
                    out.append(f'<g class="wd" data-w="{it[3]}" data-k="{it[4]}"><rect x="{x:.1f}" y="{y - size*1.35:.1f}" width="{w:.1f}" height="{lh*0.92:.1f}" fill="transparent"/>')
                for name, gx, gy, k, parts, gadv in it[1]:
                    tr = f'translate({x + gx*s:.1f},{y - gy*s:.1f}) scale({s:.4f},{-s:.4f})'
                    if parts:
                        ox = x + gx*s; aw = gadv*s
                        for a, b, kk in parts:
                            lo = ox + aw*(1-b) if b < 1 else ox - 2*size
                            hi = ox + aw*(1-a) if a > 0 else ox + aw + 2*size
                            cid = clip(lo, hi, y - 3*size, 5*size)
                            out.append(f'<g clip-path="url(#{cid})"><use href="#{gpath(name)}" transform="{tr}" class="k-{kk}"/></g>')
                        continue
                    cls = f' class="k-{k}"' if k and k != 'waqf' else ' fill="#231f20"'
                    out.append(f'<use href="#{gpath(name)}" transform="{tr}"{cls}/>')
                if len(it) > 3: out.append('</g>')
            x -= space + (extra if justify else 0)
        line = []; lw = 0
    for it in items:
        if it[0] == 'center':
            flush(False); line = [('w', g, a * s) for g, a in it[1]]; lw = sum(x[2] for x in line); flush(False); continue
        w = wid(it)
        if line and lw + w + len(line) * space > width: flush(True)
        line.append(it); lw += w
    flush(False)
    return '\n'.join(out), y + lh * 0.45
def page(sid, width=620, size=44):
    S.PATHS.clear(); S.CLIPS.clear(); S.IDS.clear()
    sura = q[sid-1]; t = []
    if sid not in (1, 9): t.append(('center', q[0]['verses'][0]['text']))
    for v in sura['verses']:
        for i, w in enumerate(v['text'].split(), 1):
            if re.fullmatch('[\u06d6-\u06dc\u06de\u06e9]+', w): continue
            t.append(('w', w, f'{sid}:{v["id"]}:{i}'))
        t.append(('ay', v['id']))
    pad = size * 0.5
    body, h = build(t, width - 2*pad, size, size * 2.05)
    css = ''.join(f'.k-{k}{{fill:{c}}}' for k, c in COL.items())
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {h:.0f}" role="img" aria-label="سورة {sura["name"]}"><style>{css}.mono .wd use{{fill:#231f20}}</style>{S.defs()}<g transform="translate({pad:.1f},0)">{body}</g></svg>'
if __name__ == '__main__':
    ids = [int(x) for x in sys.argv[1:]] or list(range(78, 115)) + [67]
    for sid in ids:
        open(f'/home/claude/app/s/{sid}.svg', 'w').write(page(sid))
        print(sid, end=' ', flush=True)
