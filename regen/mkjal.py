"""Divine name (لفظ الجلالة) in the tajweed dictionary: two rules, تفخيم and ترقيق, each with one tab per case,
in the order approved by the author (24 Dec 2026). Every place in the Quran, classified by what comes before
the name when read in connection (Hafs). Sources: Ibn al-Jazari's Muqaddima; tajweed references (see DECISIONS)."""
import json, re, collections
D = '/home/claude/app/d/'
q = json.load(open('/home/claude/q/package/dist/quran.json'))
MK = '[\u064b-\u065f\u0670\u06d6-\u06ed]'
SK = lambda w: re.sub(MK, '', w)
V = []; allw = set()
for s in q:
    for v in s['verses']:
        ws = [w for w in re.sub('[\u06d6-\u06dc\u06de\u06e9]', '', v['text']).split() if re.search('[\u0621-\u064a\u0671]', w)]
        V.append((s['id'], v['id'], ws)); allw.update(ws)
SUK = {SK(x) for x in allw if x.endswith('\u06e1')}
def isjal(w):
    k = SK(w).replace('ٱ', 'ا')
    return re.fullmatch('[وفأءتبآ]*ا?للهم?', k)
TF = ['بعد فتحة في الكلمة نفسها', 'بعد فتحة في آخر الكلمة السابقة', 'بعد ضمة في آخر الكلمة السابقة',
      'بعد ألف تسقط في الوصل وقبلها فتحة', 'بعد واو تسقط في الوصل وقبلها ضمة', 'الابتداء به']
TR = ['بعد كسرة في الكلمة نفسها', 'بعد كسرة أصلية في آخر الكلمة السابقة', 'بعد كسرة عارضة أصلها سكون',
      'بعد ياء تسقط في الوصل وقبلها كسرة', 'بعد التنوين']
def classify(ws, i):
    w = ws[i]; k = SK(w).replace('ٱ', 'ا')
    m = re.fullmatch('([وفأءتبآ]*?)(ا?)(للهم?)', k); pre, alif = m.group(1), m.group(2)
    if not alif and not pre.endswith(('ب', 'ت', 'أ', 'ء', 'آ')): return ('r', 0)          # لِلَّهِ وَلِلَّهِ فَلِلَّهِ
    if 'ب' in pre: return ('r', 0)                                                       # بِٱللَّهِ أَبِٱللَّهِ
    if pre: return ('f', 0)                                                              # وَٱللَّهُ تَٱللَّهِ ءَآللَّهُ
    if i == 0: return ('f', 5)
    p2 = re.sub('[\u06d6-\u06dc\u06de-\u06e1\u06e2-\u06ed]', '', ws[i-1]); p2 = re.sub('ا\u0652$', 'ا', p2)
    last = p2[-1]; prev = p2[-2] if len(p2) > 1 else ''
    if last in '\u064b\u064c\u064d' or (last == 'ا' and prev == '\u064b'): return ('r', 4)
    if last == '\u0650': return ('r', 2) if SK(p2) in SUK else ('r', 1)
    if last == '\u064e': return ('f', 1)
    if last == '\u064f': return ('f', 2)
    if last in 'اى': return ('f', 4) if prev in 'وُ' else ('f', 3)
    if last == 'و': return ('f', 4)
    if last == 'ي': return ('r', 3)
    raise Exception((ws[i-1], w))
TJ = json.load(open(D + 'tj.json')); C = json.load(open(D + 'tjqc.json'))
N = TJ['N']
def ni(t):
    if t not in N: N.append(t)
    return N.index(t)
WI = {x[2]: i for i, x in enumerate(C['W'])}
def wid(w):
    if w not in WI: WI[w] = len(C['W']); C['W'].append([0, [], w])
    return WI[w]
L = {('f', j): [] for j in range(6)}; L.update({('r', j): [] for j in range(5)})
NOTE = {('f', j): 'لام لفظ الجلالة مفخّمة: ' + t for j, t in enumerate(TF)}
NOTE.update({('r', j): 'لام لفظ الجلالة مرقّقة: ' + t for j, t in enumerate(TR)})
NOTE[('f', 5)] = 'لام لفظ الجلالة مفخّمة: الابتداء به. وإن وُصل بما قبله أخذ حكم ما قبله'
for s, a, ws in V:
    for i, w in enumerate(ws):
        if not isjal(w): continue
        c = classify(ws, i)
        two = c[1] != 0 and not (c == ('f', 5))
        e = [s, a, i + 1, wid(ws[i-1]) if two else wid(w), ni(NOTE[c]), wid(w) if two else -1, -1]
        L[c].append(e)
        if (s, a) == (6, 124) and i > 0 and isjal(ws[i-1]):     # رُسُلُ ٱللَّهِ ۘ ٱللَّهُ أَعۡلَمُ
            L[('f', 5)].append([s, a, i + 1, wid(w), ni('لام لفظ الجلالة مفخّمة إذا ابتُدئ به بعد الوقف على «رُسُلُ ٱللَّهِ»، ومرقّقة إذا وُصل بها'), -1, -1])
# a verse that opens with the name, read joined to the verse before it that ends in tanween (أَحَدٌ ۝ ٱللَّهُ): ترقيق
for k in range(1, len(V)):
    s, a, ws = V[k]; ps, pa, pws = V[k-1]
    if ps != s or not ws or not isjal(ws[0]) or SK(ws[0]).replace('ٱ', 'ا')[:1] != 'ا': continue
    p2 = re.sub('[\u06d6-\u06ed]', '', pws[-1]); last = p2[-1]; prev = p2[-2] if len(p2) > 1 else ''
    if last in '\u064b\u064c\u064d' or (last == 'ا' and prev == '\u064b'):
        L[('r', 4)].append([s, a, 1, wid(pws[-1]), ni('لام لفظ الجلالة مرقّقة: بعد التنوين، عند وصل الآية بالتي قبلها'), wid(ws[0]), -1])
cnt = lambda lst: {str(k): v for k, v in sorted(collections.Counter(e[0] for e in lst).items())}
ch = TJ['T'][8]; old = ch['r'][2]
assert old['t'] == 'لفظ الجلالة', old['t']
RF = {'t': 'تفخيم لفظ الجلالة', 'f': 'تُفخَّم لام لفظ الجلالة إذا سبقها فتح أو ضم، وعند الابتداء به',
      's': [{'t': t, 'x': [], 'n': cnt(L[('f', j)])} for j, t in enumerate(TF)]}
RR = {'t': 'ترقيق لفظ الجلالة', 'f': 'تُرقَّق لام لفظ الجلالة إذا سبقها كسر: متصل أو منفصل، أصلي أو عارض',
      's': [{'t': t, 'x': [], 'n': cnt(L[('r', j)])} for j, t in enumerate(TR)]}
ch['r'][2:3] = [RF, RR]
C['Q'].pop('8:2', None)
for j in range(6): C['Q'][f'8:2.{j}'] = L[('f', j)]
for j in range(5): C['Q'][f'8:3.{j}'] = L[('r', j)]
json.dump(TJ, open(D + 'tj.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(C, open(D + 'tjqc.json', 'w'), ensure_ascii=False, separators=(',', ':'))
for c, lst in L.items(): print(c, len(lst))
print('total', sum(len(v) for v in L.values()))
