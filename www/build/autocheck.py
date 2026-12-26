"""Automatic colour check of one mushaf page: lists the spots in each word that break the colouring rules.

usage: python3 autocheck.py PAGE  -> prints one line per problem: loc  kind  bbox  note
Checks:
  split   - a separate mark/dot/vowel (an ink island) painted in two colours
  sliver  - a tiny piece of one colour inside a letter of another colour
  stray   - a colour that no letter of the word should have by the rules
"""
import sys, json
sys.path.insert(0, '/home/claude/color'); sys.path.insert(0, '/home/claude/qpc')
import mushafpages as M, svgpage as S, seg
import pathops as po
QC = M.QC if hasattr(M, 'QC') else None

def islands(path):
    """separate ink shapes of the word (holes kept with their shape)"""
    return [c for _, c, _ in seg.components({'x': path})]

def area(p): return abs(seg.QC._area_path(p))

def check_word(QC, gs, cm, loc, cs):
    s, a, i = map(int, loc.split(':')); w = M.words_of(s)[a][i - 1]
    qp = QC.ppath(gs, cm[ord(cs[0])])
    pieces = QC.color_final(loc, w, qp)
    pieces = {k.split(' ')[0]: v for k, v in pieces.items()}
    total = area(qp)
    allowed = set(S.char_kinds(w)) | set(k.split(' ')[0] for k in S.tag_al(w, S.char_kinds(w)) if k)
    probs = []
    for k in pieces:
        if k not in allowed and area(pieces[k]) > 0.002 * total:
            probs.append(('stray', k, QC.bounds(pieces[k])))
    for isl in islands(qp):
        ia = area(isl)
        parts = {}
        for k, p in pieces.items():
            x = po.op(isl, p, po.PathOp.INTERSECTION); xa = area(x)
            if xa > 0.004 * ia: parts[k] = (xa, x)
        if ia < 0.08 * total:                       # a mark, dot or vowel: must be one colour
            if len(parts) > 1:
                probs.append(('split', '+'.join(sorted(parts)), QC.bounds(isl)))
        else:                                       # a letter body: no tiny fragments of another colour
            for k, (xa, x) in parts.items():
                for _, comp, _ in seg.components({k: x}):
                    ca = area(comp)
                    if ca < 0.012 * ia and ca < 0.006 * total * 4:
                        probs.append(('sliver', k, QC.bounds(comp)))
    return w, probs

def main(page):
    QC, gs, cm = M.qpc_words(page)
    out = []
    for l in M.load(page):
        if l['type'] != 'text': continue
        for wd in l['words']:
            if M.DIG.fullmatch(wd['word']): continue
            cs = [c for c in wd['qpcV2'] if c != ' ']
            if wd['word'].startswith('\u06de') and len(cs) > 1: cs = cs[1:]
            w, probs = check_word(QC, gs, cm, wd['location'], cs)
            for kind, col, b in probs:
                out.append({'loc': wd['location'], 'w': w, 'kind': kind, 'col': col, 'b': [round(v) for v in b]})
    return out

if __name__ == '__main__':
    res = main(int(sys.argv[1]))
    json.dump(res, open(f'/tmp/check{sys.argv[1]}.json', 'w'), ensure_ascii=False)
    for r in res: print(r['loc'], r['w'], r['kind'], r['col'], r['b'])
    print(len(res), 'problems in', len({r['loc'] for r in res}), 'words')
