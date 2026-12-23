"""Adds the «الوصل بين كلمتين» tables: a word whose first letter has shadda from idgham, read together with the word before it.
Run after classify.py (with ALLQ=1 for the whole Quran)."""
import json, re, collections, os
ONLYALL = os.environ.get("ALLQ") == "1"
src = open('/home/claude/q/classify.py').read().split("for _w in")[0]
exec(src.replace('ALLQ = os.environ.get("ALLQ") == "1"', 'ALLQ=True'))  # every word of the Quran, so a pair's first word is known
ex = {w for w in words if '\u0651' in units(w)[0][1]}
Q = json.load(open('/home/claude/q/package/dist/quran.json'))
TAN = '\u064b\u064c\u064d\u0657\u065e\u0656'
NAMES = ['تنوين يُدغم فيما بعده', 'نون ساكنة تُدغم فيما بعدها', 'ساكن آخر يُدغم في مثله أو قريبه']
def kind(p):
    if any(c in TAN for c in p[-3:]): return 0
    b = re.sub('[\u0670\u06e5\u06e6\u0653]', '', p)
    if re.search('ن[\u06e1\u0652]?$', b): return 1
    return 2
nl = lambda w: sum(1 for c in w if '\u0621' <= c <= '\u064a' or c == '\u0671')
P = [collections.OrderedDict() for _ in NAMES]
for s in Q:
    if not ONLYALL and not 78 <= s['id'] <= 114: continue
    for v in s['verses']:
        toks = [t for t in (''.join(c for c in t if c not in WAQF) for t in v['text'].split()) if t]
        for i, w in enumerate(toks):
            if i == 0 or w not in ex: continue
            p = toks[i-1]; pr = p + ' ' + w
            P[kind(p)].setdefault(pr, []).append(f'{s["name"]} {v["id"]}')
out = '/home/claude/q/tables_all.json' if ONLYALL else "/home/claude/q/tables.json"
T = json.load(open(out))
for k in NAMES: T.pop(k, None)
for name, d in zip(NAMES, P):
    T[name] = [dict(w=pr, n=nl(pr), c=len(l), loc='، '.join(l), note='') for pr, l in d.items()]
    print(name, len(d), sum(len(l) for l in d.values()), list(d)[:5])
json.dump(T, open(out, 'w'), ensure_ascii=False)
