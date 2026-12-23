"""ترتيب الكلمات داخل كل جدول (قاعدة مصحف التهجي):
1) بعدد الحروف: ثنائية ثم ثلاثية ثم رباعية…
2) في تنوين الفتح: الكلمات التي تلحقها ألف التنوين أولًا، ثم التي لا تلحقها (سَمَآءٗ، نَبَإٗ، ـةٗ، هُدٗى)، وكلٌّ بعدد الحروف.
2ب) في جداول المد: بموضع المد في الكلمة، الأقرب للبداية أولًا (قَالَ قبل لَهَا).
3) بحركة الحرف الأول: فتحة ثم كسرة ثم ضمة ثم همزة الوصل.
4) ثم بترتيب ورود الكلمة في المصحف."""
import json, re, sys
sys.path.insert(0, '/home/claude/color')
from svgpage import char_kinds
MADD = {'مد بالألف','ألف لينة قائمة — أسماء','ألف لينة قائمة — أفعال','ألف لينة قائمة — حروف','ألف لينة على صورة الياء — أسماء','ألف لينة على صورة الياء — أفعال','ألف لينة على صورة الياء — حروف','مد بالواو','مد بالياء','شدة وفتحة مع مد بالألف','شدة وكسرة مع مد بالياء','شدة وضمة مع مد بالواو'}
L = lambda ch: '\u0621' <= ch <= '\u064a' or ch == '\u0671'
def mp(w):
    """رقم الحرف الذي فيه المد (أول مد في الكلمة)."""
    w = w.split(' ')[0]; n = 0; prev = ''; i = 0
    while i < len(w):
        ch = w[i]
        if L(ch):
            n += 1; j = i + 1; m = ''
            while j < len(w) and not L(w[j]): m += w[j]; j += 1
            bare = not any(c in m for c in '\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u06e1\u0657\u065e\u0656')
            if n > 1 and bare and ((ch in 'اى' and '\u064e' in prev) or (ch == 'و' and '\u064f' in prev) or (ch == 'ي' and '\u0650' in prev)): return n
            if ch == 'آ' or (ch in 'أا' and '\u0653' in m): return n
            if any(c in m for c in '\u0670\u06e5\u06e6'): return n + 1
            prev = m; i = j
        else: i += 1
    return 99
TF = {'تنوين بالفتح', 'تنوين بالفتح مع شدة'}
def tg(w):
    """0: بعد تنوين الفتح ألف التنوين (كِتَٰبٗا)، 1: لا تلحقه ألف (سَمَآءٗ، نَبَإٗ، جَنَّةٗ، هُدٗى)."""
    for k, ch in enumerate(w):
        if ch in '\u064b\u0657':
            j = k + 1
            while j < len(w) and not L(w[j]): j += 1
            return 0 if j < len(w) and w[j] == 'ا' else 1
    return 1
LAM = {'لام قمرية', 'لام شمسية'}
import re as _re
_LR = _re.compile('(?:\u0671|\u0627|ل[\u064e\u0650])ل[\u06e1\u0652]?([\u0621-\u064a])([^\u0621-\u064a\u0671 ]*)')
def lam(w):
    """حركة الحرف الذي بعد لام التعريف (0 فتحة، 1 كسرة، 2 ضمة، 3 غير ذلك) ورقم الحرف نفسه للترتيب الأبجدي."""
    m = _LR.search(w)
    if not m: return 3, 0
    v = m.group(2)
    r = 0 if '\u064e' in v or '\u064b' in v or '\u0653' in v else 1 if '\u0650' in v or '\u064d' in v else 2 if '\u064f' in v or '\u064c' in v else 3
    return r, ord(m.group(1))
def sak(w):
    """أول حرف ساكن: حركة ما قبله (0 فتحة، 1 كسرة، 2 ضمة)، رقم الحرف الساكن أبجديًّا، موضعه في الكلمة، وحركة ما بعده (0 فتحة، 1 كسرة، 2 ضمة، 3 غير ذلك أو آخر الكلمة)."""
    vw = lambda m: 0 if '\u064e' in m else 1 if '\u0650' in m else 2 if '\u064f' in m else 3
    i = 0; prev = None; n = 0
    while i < len(w):
        if not L(w[i]): i += 1; continue
        ch = w[i]; j = i + 1; m = ''; n += 1
        while j < len(w) and not L(w[j]): m += w[j]; j += 1
        sk = ('\u06e1' in m or '\u0652' in m or m.strip() == '') and ch not in 'اٱى'
        if prev is not None and sk:
            k = j + 1; nm = ''
            while k < len(w) and not L(w[k]): nm += w[k]; k += 1
            return vw(prev), ord(ch), n, (vw(nm) if j < len(w) else 3)
        prev = m; i = j
    return 3, 0, 9, 3
SH = {'فتحة وكسرة فقط': '\u0650', 'حركات قصيرة فيها ضمة أو غيرها': '\u064f'}
def shp(w, key):
    """نمط الحركات حرفًا حرفًا (0 فتحة، 1 كسرة، 2 ضمة، 3 غير ذلك)، والحروف التي عليها الحركة المميزة للجدول (الكسرة أو الضمة)."""
    pt = ''; kl = ''; i = 0
    while i < len(w):
        if not L(w[i]): i += 1; continue
        ch = w[i]; j = i + 1; m = ''
        while j < len(w) and not L(w[j]): m += w[j]; j += 1
        pt += '0' if '\u064e' in m else '1' if '\u0650' in m else '2' if '\u064f' in m else '3'
        if key in m: kl += ch
        i = j
    if key == '\u064f':
        # جدول الضمة: الأقرب موضعًا للضمة أولًا (الحرف الأول، ثم الثاني، ثم آخر الكلمة)، وبعد الضمة: كسرة ثم فتحة ثم ضمة (قُتِلَ قبل كُتَبَ)
        p = next((str(x) for x in range(len(pt)) if pt[x] == '2'), '9')
        r1 = {'1': 'a', '0': 'b', '2': 'c', '3': 'd'}; r2 = {'0': 'a', '1': 'b', '2': 'c', '3': 'd'}
        return p + ''.join((r1 if x == int(p) + 1 else r2)[c] for x, c in enumerate(pt)), kl
    # جدول الكسرة: حركة الحرف الأول (فتحة ثم كسرة)، ثم الأقرب موضعًا للكسرة، ثم بقية النمط: فتحة ثم كسرة
    p = next((str(x) for x in range(1, len(pt)) if pt[x] == '1'), '9')
    return pt[:1] + p + pt[1:], kl
def tm(w):
    """حركة التاء المربوطة: 0 فتحة، 1 كسرة، 2 ضمة، 3 تنوين فتح، 4 تنوين كسر، 5 تنوين ضم، 6 غير ذلك."""
    k = w.rfind('ة')
    if k < 0: return 6
    m = ''; j = k + 1
    while j < len(w) and not L(w[j]): m += w[j]; j += 1
    for r, cs in enumerate(['\u064e', '\u0650', '\u064f', '\u064b\u0657', '\u064d\u0656', '\u064c\u065e']):
        if any(c in m for c in cs): return r
    return 6
ABC = 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'
FOLD = {'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا', 'ء': 'ا', 'ة': 'ت', 'ى': 'ي', 'ئ': 'ي', 'ؤ': 'و'}
def rk(ch):
    """رقم الحرف في الترتيب الهجائي (أ ب ت ث…)."""
    ch = FOLD.get(ch, ch)
    return ABC.index(ch) + 1 if ch in ABC else 99
def ak(w):
    return ''.join('%02d' % rk(c) for c in w if L(c))
TAN = {'تنوين بالفتح', 'تنوين بالكسر', 'تنوين بالضم', 'تنوين بالفتح مع شدة', 'تنوين بالكسر مع شدة', 'تنوين بالضم مع شدة'}
def tl(w):
    """الحرف الذي عليه التنوين."""
    last = ''
    for c in w:
        if L(c): last = c
        if c in '\u064b\u064c\u064d\u0657\u065e\u0656': return rk(last)
    return 99
# === ترتيب جدول المقطع الساكن بالوزن الصوتي (قواعد المؤلف، ديسمبر ٢٠٢٦) ===
sys.path.insert(0, '/home/claude/mujam')
from boxes import segs_of
LENN = {2: 'ثنائية', 3: 'ثلاثية', 4: 'رباعية', 5: 'خماسية', 6: 'سداسية فأكثر'}
VN = ['فتح', 'كسر', 'ضم', 'سكون']
def _vow(t):
    return 0 if '\u064e' in t else 1 if '\u0650' in t else 2 if '\u064f' in t else 3
def syl(w):
    """مقاطع الكلمة: [(نوع 0 قصير/1 ساكن، الحركة، الحرف الساكن)]، أو None إن كان فيها حرف مكتوب لا يُنطق."""
    out = []
    for k, ix, seg, _ in segs_of(w):
        t = ''.join(w[j] for j in ix)
        if k == 'silent': return None
        bs = [w[j] for j in ix if L(w[j])]
        out.append((1 if k == 'sakin' else 0, _vow(t), bs[-1] if k == 'sakin' and bs else ''))
    return out
ALLW = None
HELP = [('و', '\u064e'), ('ف', '\u064e'), ('ب', '\u0650'), ('ك', '\u064e'), ('ل', '\u064e\u0650')]
def helper(w):
    """الحرف المساعد في أول الكلمة (1 الواو، 2 الفاء، 3 الباء، 4 الكاف، 5 اللام) وبقية الكلمة، إن كانت البقية كلمة قرآنية مستقلة."""
    if len(w) < 2: return 0, w
    for r, (ch, vs) in enumerate(HELP, 1):
        if w[0] == ch and w[1] in vs:
            rest = w[2:]
            if sum(1 for c in rest if L(c)) >= 2 and rest in ALLW: return r, rest
    return 0, w
def inner(r):
    """الترتيب داخل الوزن: الساكن في آخر الكلمة فقط ← هجائيًّا من أولها؛ الساكن في الحرف الثاني ← حسب الحروف الساكنة؛ وإلا ← الحرف الأول ثم الحروف الساكنة."""
    S = syl(r) or []
    sk = ''.join('%02d' % rk(c) for t, v, c in S if t == 1)
    letters = [c for c in r if L(c)]
    pos = []; n = 0
    for k, ix, seg, _ in segs_of(r):
        for j in ix:
            if L(r[j]): n += 1
        if k == 'sakin': pos.append(n)
    if pos and pos[0] == len(letters) and len(pos) == 1: return ak(r)
    if pos and pos[0] == 2: return sk + '|' + ak(r)
    return '%02d' % rk(letters[0]) + sk + '|' + ak(r) if letters else ak(r)
def sakin_order(e):
    w = e['w']; n = min(max(e['n'], 2), 6); S = syl(w)
    if S is None or not any(t for t, v, c in S):
        e['sg'] = f'{n}|9'; e['sl'] = f'{LENN[n]}: فيها ألف مكتوبة لا تُنطق (لها قاعدة خاصة)'
    else:
        i = next(k for k, x in enumerate(S) if x[0] == 1)
        lp = 0; pos = 0
        for k, ix, seg, _ in segs_of(w):
            pos += sum(1 for j in ix if L(w[j]))
            if k == 'sakin': lp = pos; break
        vb = S[i][1]; va = S[i + 1][1] if i + 1 < len(S) else 3
        cnt = sum(t for t, v, c in S)
        seq = ''.join(f'{v}{t}' for t, v, c in S)
        e['sg'] = f'{n}|{min(lp, 8)}{vb}{va}|{cnt}|{seq}'
        e['sl'] = f'{LENN[n]}: ' + ' + '.join(('ساكن' if t else 'قصير') + ' ب' + VN[v] for t, v, c in S)
    h, r = helper(w)
    e['so'] = f'{h}|' + inner(r)
for f in ['tables.json', 'tables_all.json']:
    T = json.load(open(f))
    if ALLW is None:
        ALLW = {e['w'] for es in json.load(open('tables_all.json')).values() for e in es if ' ' not in e['w']}
    for e in T.get('مقطع ساكن', []): sakin_order(e)
    for c, es in T.items():
        for e in es:
            e['ak'] = ak(e['w'].split(' ')[0])
            e['tl'] = tl(e['w']) if c in TAN else 0
            e['mp'] = mp(e['w']) if c in MADD else 0
            if c.startswith('ألف لينة'): e['mp'] = e['n']
            if c in MADD: e['ms'] = 1 if 'sakin' in char_kinds(e['w'].split(' ')[0]) else 0  # المد الذي معه مقطع ساكن في آخر مجموعته
            if c in TF: e['tg'] = tg(e['w'])
            if c == 'التاء المربوطة': e['tm'] = tm(e['w'])
            if c in LAM: e['lv'], e['lc'] = lam(e['w'])
            if c in SH: e['pt'], e['kl'] = shp(e['w'], SH[c])
            if c == 'مقطع ساكن': e['lv'], e['lc'], e['sp'], e['sa'] = sak(e['w'])
            if e.get('lc'): e['lc'] = rk(chr(e['lc']))
            if e.get('kl'): e['kl'] = ''.join('%02d' % rk(x) for x in e['kl'])
    json.dump(T, open(f, 'w'), ensure_ascii=False)
T = json.load(open('tables.json'))
for c in ['مد بالألف','مد بالياء']:
    print(c, [(e['w'], e['mp']) for e in T[c] if e['n'] == 3][:14])
