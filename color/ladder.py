"""سُلّم القراءة لسورة الإخلاص: صور الكلمات ومقاطع تهجيها، لكل آية."""
import json, sys, re
sys.path.insert(0, '/home/claude/color'); sys.path.insert(0, '/home/claude/mujam')
import svgpage as S
from svgpage import shape, char_kinds, tag_al, gpath, clip, COL
from boxes import segs_of, fname, isbase
q = json.load(open('/home/claude/q/package/dist/quran.json'))
NJ = set('اٱأإآدذرزوؤءةى')
SIZE = 60


def svg(g, adv, size=SIZE):
    s = size / S.UPEM; w = adv * s; base = size * 1.35; out = []
    for name, gx, gy, k, parts, gadv in g:
        tr = f'translate({gx*s:.1f},{base - gy*s:.1f}) scale({s:.4f},{-s:.4f})'
        if parts:
            ox = gx*s; aw = gadv*s
            for a, b, kk in parts:
                lo = ox + aw*(1-b) if b < 1 else ox - 2*size
                hi = ox + aw*(1-a) if a > 0 else ox + aw + 2*size
                cid = clip(lo, hi, -size, 5*size)
                out.append(f'<g clip-path="url(#{cid})"><use href="#{gpath(name)}" transform="{tr}" class="k-{kk}"/></g>')
            continue
        cls = f' class="k-{k}"' if k and k != 'waqf' else ' fill="#231f20"'
        out.append(f'<use href="#{gpath(name)}" transform="{tr}"{cls}/>')
    pad = size * .12
    return f'<svg viewBox="{-pad:.1f} 0 {w+2*pad:.1f} {size*2.05:.1f}" style="--r:{(w+2*pad)/(size*2.05):.3f}">' + ''.join(out) + '</svg>'


def bases(w, ix): return [w[j] for j in ix if isbase(w[j])]


def boxes(w):
    ks = char_kinds(w); Sg = segs_of(w); bx = []
    for n, (k, ix, seg, _) in enumerate(Sg):
        txt = ''.join(w[j] for j in ix); kk = [ks[j] for j in ix]
        pb = bases(w, Sg[n-1][1]) if n else []; nb = bases(w, Sg[n+1][1]) if n+1 < len(Sg) else []; mb = bases(w, ix)
        if pb and pb[-1] not in NJ and mb and mb[0] != 'ء': txt = '\u200d'+txt; kk = [kk[0]]+kk
        if nb and mb and mb[-1] not in NJ and nb[0] != 'ء': txt = txt+'\u200d'; kk = kk+[kk[-1]]
        g, a = shape(txt, kk)
        bx.append([svg(g, a, 44), fname(k, seg), k])
    # ٱ + doubled lam (ٱلَّذِي، وَٱلَّيۡلِ): one syllable box, as ٱل + a sun letter already is
    for i in range(len(bx) - 1):
        if bx[i][2] == 'wasl' and bx[i+1][2] == 'shadda' and '\u0671\u0644' in ''.join(w[j] for j in Sg[i][1] + Sg[i+1][1]):
            ix = Sg[i][1] + Sg[i+1][1]; txt = ''.join(w[j] for j in ix); kk = [ks[j] for j in ix]
            pb = bases(w, Sg[i-1][1]) if i else []
            if pb and pb[-1] not in NJ: txt = '\u200d' + txt; kk = [kk[0]] + kk
            if i + 2 < len(Sg) and bases(w, Sg[i+1][1])[-1] not in NJ and bases(w, Sg[i+2][1])[:1] != ['ء']: txt += '\u200d'; kk = kk + [kk[-1]]
            g, a = shape(txt, kk)
            bx[i:i+2] = [[svg(g, a, 44), bx[i+1][1], 'shamsi+']]
            break
    return bx


S.PATHS.clear(); S.CLIPS.clear(); S.IDS.clear()
SID=int(sys.argv[1]) if len(sys.argv)>1 else 112
A = []
for v in q[SID-1]['verses']:
    ws = []
    for w in v['text'].split():
        if re.fullmatch('[\u06d6-\u06dc\u06de\u06e9]+', w): continue
        g, a = shape(w, tag_al(w, char_kinds(w)))
        ws.append(dict(w=w, s=svg(g, a), b=boxes(w)))
    A.append(ws)
css = ''.join(f'#lad .k-{k}{{fill:{c}}}' for k, c in COL.items())
D = S.defs()
D = re.sub(r'<symbol id="ayahmark".*?</symbol>', '', D)
out = json.dumps(dict(A=A, D=D, C=css), ensure_ascii=False)
out = re.sub(r'(id=\\?"|href=\\?"#|url\(#)([gc]\d+)', lambda m: m.group(1)+f'L{SID}'+m.group(2), out)
open(f'/home/claude/app/lad{SID}.json', 'w').write(out)
print(SID,len(out), [len(x) for x in A]); import collections; print(collections.Counter(b[2] for a in A for x in a for b in x['b']))
