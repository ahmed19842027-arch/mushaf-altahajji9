import json, collections
q = json.load(open("/home/claude/q/package/dist/quran.json"))
WAQF = set('\u06d6\u06d7\u06d8\u06d9\u06da\u06db\u06dc\u06de\u06e9')
V = {'\u064e': 'a', '\u0650': 'i', '\u064f': 'u'}
SUK = set('\u0652\u06e1'); SHD = '\u0651'
TAN = {'\u064b': 'ta', '\u0657': 'ta', '\u064c': 'tu', '\u065e': 'tu', '\u064d': 'ti', '\u0656': 'ti'}
DAG = '\u0670'; MADDAH = '\u0653'; SILA = set('\u06e5\u06e6'); SILENT = set('\u06e0\u06df'); IQLAB = set('\u06e2\u06ed')
def isbase(ch): return ('\u0621' <= ch <= '\u064a' and ch != '\u0640') or ch == '\u0671'

def units(w):
    us = []
    for ch in w:
        if isbase(ch): us.append([ch, []])
        elif ch == '\u0640': us.append(['ـ', []])
        else:
            if not us: return None
            us[-1][1].append(ch)
    out = []
    for l, m in us:  # normalise tatweel
        if l == 'ـ':
            if '\u0654' in m: out.append(['ء', [x for x in m if x != '\u0654']])
            elif out: out[-1][1] += m
        else: out.append([l, m])
    return out

def analyse(w):
    us = units(w)
    if not us: return None
    F = set(); vow = set(); shv = set(); n = len(us); kinds = []
    # الألف الخنجرية تُنطق ألفًا فتُعدّ حرفًا (بَٰعِدۡ رباعية، ءَاثَٰرِ خماسية)، إلا إذا كانت فوق ى أو و أو ا أو ي
    n += sum(1 for l, m in us if '\u0670' in m and l not in 'ىواي')
    for k, (l, m) in enumerate(us):
        ms = set(m); prev = kinds[-1] if kinds else None
        pv = us[k-1][1] if k else []
        v = [V[x] for x in m if x in V]
        t = [TAN[x] for x in m if x in TAN]
        if ms & SILENT or ('\u0652' in ms and l in 'وي'): F.add('silent'); kinds.append('silent'); continue
        if '\u06e5' in ms: F.add('maddW')
        if '\u06e6' in ms: F.add('maddY')
        if MADDAH in ms and l in 'أإ' and not v: F.add('maddA'); kinds.append('maddA'); continue
        if ms & IQLAB: F.add('iqlab')
        if DAG in ms:
            F.add('maddA')
            if l == 'ى': F.add('maqsura'); kinds.append('maddA'); continue
        if t:
            F.add(t[0]); kinds.append('tan')
            if SHD in ms: F.add('shadda')
            continue
        if l == '\u0671' and not v: F.add('wasl'); kinds.append('wasl'); continue
        if SHD in ms:
            F.add('shadda'); shv.update(v); kinds.append('shd'); continue
        if ms & SUK:
            F.add('sukun'); kinds.append('suk')
            if l == 'ل' and prev == 'wasl': F.add('lamQ')
            continue
        if v: vow.update(v); kinds.append('v'); continue
        # bare letter
        if prev == 'tan' and l in 'اى': kinds.append('tanalif'); continue
        if l == 'ى': F.add('maqsura'); F.add('maddA'); kinds.append('maddA'); continue
        if l == 'ا':
            if prev == 'maddW': F.add('silent'); kinds.append('silent'); continue
            if 'a' in [V.get(x) for x in pv] or prev == 'shd' and '\u064e' in pv: F.add('maddA'); kinds.append('maddA'); continue
        if l == 'و' and '\u064f' in pv: F.add('maddW'); kinds.append('maddW'); continue
        if l == 'ي' and '\u0650' in pv: F.add('maddY'); kinds.append('maddY'); continue
        if l == 'ل' and prev == 'wasl' and k+1 < n and SHD in us[k+1][1]: F.add('lamS'); kinds.append('lamS'); continue
        if l in 'نملبد': F.add('sukun'); F.add('hidden'); kinds.append('suk'); continue
        F.add('bare_' + l); kinds.append('bare')
    sk = ''.join(l for l, _ in us)
    import re as _re
    if _re.search('لله(م)?$', sk) and SHD in ''.join(''.join(m) for _, m in us): F.add('jalala')
    return dict(n=n, F=F, vow=vow, shv=shv)

import os
ALLQ = os.environ.get("ALLQ") == "1"
words = collections.OrderedDict()
for c in q:
    if not ALLQ and not 78 <= c["id"] <= 114: continue
    for v in c["verses"]:
        for _ti, tok in enumerate(v["text"].split(), 1):
            w = ''.join(ch for ch in tok if ch not in WAQF)
            if not w: continue
            if v['id'] <= 2 and w in {'الٓمٓ','الٓمٓصٓ','الٓر','الٓمٓر','كٓهيعٓصٓ','طه','طسٓمٓ','طسٓ','يسٓ','صٓ','حمٓ','عٓسٓقٓ','قٓ','نٓ'}: continue  # الحروف المقطعة
            e = words.get(w)
            if e is None:
                a = analyse(w)
                if a is None: continue
                e = words[w] = dict(a, loc=[])
            e["loc"].append(f'{c["name"]} {v["id"]}')
            e.setdefault('occ', []).append((c['id'], v['id'], _ti))

for _w in [w for w in words if '\u0651' in units(w)[0][1]]: del words[_w]
def only(F, allowed): return F <= allowed
T = collections.OrderedDict()
def add(key, cond):
    T[key] = [w for w, e in words.items() if cond(e)]
short = lambda e: not e['F'] and not e['shv']
add('فتحة فقط', lambda e: short(e) and e['vow'] == {'a'})
add('فتحة وكسرة فقط', lambda e: short(e) and e['vow'] == {'a', 'i'})
add('حركات قصيرة فيها ضمة أو غيرها', lambda e: short(e) and e['vow'] not in ({'a'}, {'a', 'i'}))
add('مقطع ساكن', lambda e: e['F'] - {'hidden'} == {'sukun'} and not e['shv'])
add('مد بالألف', lambda e: e['F'] - {'sukun', 'hidden'} == {'maddA'} and not e['shv'])
add('مد بالواو', lambda e: e['F'] - {'sukun', 'hidden'} == {'maddW'} and not e['shv'])
add('مد بالياء', lambda e: e['F'] - {'sukun', 'hidden'} == {'maddY'} and not e['shv'])
add('لام قمرية', lambda e: 'lamQ' in e['F'])
add('لام شمسية', lambda e: 'lamS' in e['F'] and 'jalala' not in e['F'])
add('شدة وفتحة', lambda e: e['F'] == {'shadda'} and e['shv'] == {'a'})
add('شدة وكسرة', lambda e: e['F'] == {'shadda'} and e['shv'] == {'i'})
add('شدة وضمة', lambda e: e['F'] == {'shadda'} and e['shv'] == {'u'})
add('شدة وفتحة مع مد بالألف', lambda e: e['F'] == {'shadda', 'maddA'} and e['shv'] == {'a'})
add('شدة وكسرة مع مد بالياء', lambda e: e['F'] == {'shadda', 'maddY'} and e['shv'] == {'i'})
add('شدة وضمة مع مد بالواو', lambda e: e['F'] == {'shadda', 'maddW'} and e['shv'] == {'u'})
for nm, k in [('بالفتح', 'ta'), ('بالكسر', 'ti'), ('بالضم', 'tu')]:
    add('تنوين ' + nm, lambda e, k=k: k in e['F'] and 'shadda' not in e['F'])
for nm, k in [('بالفتح', 'ta'), ('بالكسر', 'ti'), ('بالضم', 'tu')]:
    add('تنوين ' + nm + ' مع شدة', lambda e, k=k: k in e['F'] and 'shadda' in e['F'])
add('ألف مقصورة (على، إلى، بلى)', lambda e: 'maqsura' in e['F'])
import re as _rl
_LAY=_rl.compile('\u0651?\u064e\u0651?ا\u0653?$')
# === الألف اللينة (قائمة أو على صورة الياء) مصنّفة اسمًا وفعلًا وحرفًا من المدوّنة القرآنية (corpus.quran.com) ===
import collections as _co
_MC = _co.defaultdict(list)
for _ln in open('/tmp/qm/quran-morphology/quran-morphology.txt', encoding='utf-8'):
    _p = _ln.rstrip('\n').split('\t')
    if len(_p) < 4: continue
    _s, _a, _w, _g = map(int, _p[0].split(':')); _MC[(_s, _a, _w)].append((_p[1], _p[2], _p[3].split('|')))
_NW = _co.Counter(); _NQ = {}
for (_s, _a, _w) in _MC: _NW[(_s, _a)] = max(_NW[(_s, _a)], _w)
for _c in q:
    for _v in _c['verses']: _NQ[(_c['id'], _v['id'])] = len(_v['text'].split())
_BADV = {k for k in _NQ if _NQ[k] != _NW[k]}
_DUAL = _rl.compile('^([123]?[MF]?D)$')
_LET = lambda x: _rl.sub('[^\u0621-\u064a\u0671]', '', x)
def _lay(occ, kind):
    """kind 'A' للألف القائمة، 'Y' للألف على صورة الياء. يرجع نوع الكلمة في هذا الموضع: N أو V أو P، أو None."""
    if occ[:2] in _BADV: return None
    segs = _MC.get(occ)
    if not segs: return None
    stems = [x for x in segs if 'PREF' not in x[2] and 'SUFF' not in x[2]]
    if not stems: return None
    st = stems[-1]; raw = st[0]; f = st[2]
    if 'PRON' in f or any(_DUAL.match(t) for t in f): return None
    if kind == 'A':
        if not _LET(raw).endswith('ا') or _rl.search('[\u064b-\u064d]ا', raw) or _rl.search('ا[\u06df\u06e0]', raw): return None
        _lem = next((t[4:] for t in f if t.startswith('LEM:')), '')
        if _lem and not _rl.sub('[^\u0621-\u064a]', '', _lem).endswith(('ا', 'ى')): return None
    return st[1]
_POS = {'N': 'أسماء', 'V': 'أفعال', 'P': 'حروف'}
_AMB = []
def _cls(w, kind):
    c = _co.Counter(x for x in (_lay(o, kind) for o in words[w].get('occ', [])) if x)
    if not c: return None
    if len(c) > 1: _AMB.append((w, dict(c)))
    return c.most_common(1)[0][0]
_SA = {k: [] for k in _POS}; _SY = {k: [] for k in _POS}; _TOMADD = []
for w in words:
    if 'ا' in w and 'maqsura' not in words[w]['F']:
        k = _cls(w, 'A')
        if not k and _LAY.search(w): _TOMADD.append(w); continue
        if not k: continue
        _SA[k].append(w)
    elif 'maqsura' in words[w]['F']:
        k = _cls(w, 'Y')
        if k: _SY[k].append(w)
        else: _SY['N'].append(w)  # احتياط: لا يضيع شيء
del T['ألف مقصورة (على، إلى، بلى)']
for k, nm in _POS.items(): T[f'ألف لينة قائمة — {nm}'] = _SA[k]
for k, nm in _POS.items(): T[f'ألف لينة على صورة الياء — {nm}'] = _SY[k]
_LAYW = {w for v in _SA.values() for w in v}
T['مد بالألف'] = [w for w in dict.fromkeys(T['مد بالألف'] + _TOMADD) if w not in _LAYW]
print('AMB', len(_AMB), _AMB[:30]); print('TOMADD', len(_TOMADD))

import sys as _s; _s.path.insert(0, '/home/claude/color'); _s.path.insert(0, '/home/claude/tajweed')
import colorize as _cz, engine as _en
def _kinds(w):
    return {k for k, _ in _cz.word_units(_en.units(w, 0, 0)[0])}
T['مقطع ساكن'] = [w for w in T['مقطع ساكن'] if not w.endswith('تۡ')]
T['التاء المربوطة'] = [w for w in words if 'ة' in w]
T['التاء المفتوحة'] = [w for w in words if _kinds(w) & {'maftuha', 'maftuha+tanween'}]
T['همزة وصل في ال'] = [w for w, e in words.items() if 'ٱل' in w and 'jalala' not in e['F']]
T['لفظ الجلالة'] = [w for w, e in words.items() if 'jalala' in e['F']]
T['همزة وصل في غير ال'] = [w for w, e in words.items() if 'ٱ' in w and 'ٱل' not in w]
# === حروف تُكتب ولا تُنطق (الرمادي في المصحف): الألف الفارقة، وحروف أخرى ===
_FAR = _rl.compile('و[^\u0621-\u064a\u0671]*ا[^\u0621-\u064a\u0671]*$')
_SIL = [w for w in words if any(k.startswith('silent') for k in _kinds(w)) or _rl.search('[\u0652\u06df\u06e0]', w)]
T['حروف تكتب ولا تنطق — الألف الفارقة'] = [w for w in _SIL if _FAR.search(w)]
T['حروف تكتب ولا تنطق — حروف أخرى'] = [w for w in _SIL if not _FAR.search(w)]
# === قواعد التاء التي اعتمدها المؤلف (ديسمبر ٢٠٢٦) ===
# ١) كل كلمة آخرها تاء (ساكنة أو متحركة أو منوّنة، ولو كانت من أصل الكلمة) تنتقل من أي جدول إلى التاء المفتوحة،
#    إلا الكلمة التي فيها لام قمرية أو شمسية فتبقى في جداول اللام وتخرج من جدولي التاء.
# ٢) في جداول الحركات القصيرة الثلاثة: كلمة التاء المربوطة تخرج إلى جدولها. وفي باقي الجداول تبقى (وَسَبۡعَة تبقى في الساكن).
# ٣) لَفَسَدَتَا إلى المد بالألف.
import re as _r2
_TEND = _r2.compile('ت[\u064b-\u0652\u0656\u0657\u065e\u06e1]*$')
_haslam = lambda w: bool(words[w]['F'] & {'lamQ', 'lamS'})
_mf = [w for w in words if _TEND.search(w) and not _haslam(w)]
_mfs = set(_mf)
_SHORT = ['فتحة فقط', 'فتحة وكسرة فقط', 'حركات قصيرة فيها ضمة أو غيرها']
_KEEP = {'التاء المفتوحة', 'التاء المربوطة', 'لام قمرية', 'لام شمسية', 'همزة وصل في ال', 'لفظ الجلالة'}
for _k in list(T):
    if _k not in _KEEP: T[_k] = [w for w in T[_k] if w not in _mfs]
for _k in _SHORT: T[_k] = [w for w in T[_k] if 'ة' not in w]
T['التاء المفتوحة'] = [w for w in dict.fromkeys(T['التاء المفتوحة'] + _mf) if not _haslam(w)]
T['التاء المربوطة'] = [w for w in T['التاء المربوطة'] if not _haslam(w)]
_LF = 'لَفَسَدَتَا'
if _LF in words:
    for _k in _SHORT: T[_k] = [w for w in T[_k] if w != _LF]
    if _LF not in T['مد بالألف']: T['مد بالألف'].append(_LF)
# === الوقف على الحرف المشدد (المهارة العاشرة للشدة): كل كلمة آخر حرف فيها مشدد، بلونها كما في المصحف ===
_SHE = _r2.compile('\u0651[\u064c-\u0652\u0656\u065e\u0670]*[\u06d6-\u06ed]*$')
T['الوقف على الحرف المشدد'] = [w for w in words if _SHE.search(w) and not _r2.search('[\u064b\u0657\u06e5\u06e6]', w[-3:])]
for k, ws in T.items():
    print(f'{k}: {len(ws)}  ', ' '.join(ws[:12]))
other = collections.Counter(f for e in words.values() for f in e['F'] if f.startswith('bare'))
print('bare letters:', other)
def note(w):
    e=words[w]; out=[]
    if 'hidden' in e['F']: out.append('فيها ساكن بلا علامة سكون في المصحف (إخفاء أو إدغام)')
    us=units(w)
    if us and '\u0651' in us[0][1]: out.append('الشدة على أول حرف سببها الإدغام مع الكلمة السابقة')
    return '؛ '.join(out)
json.dump({k: [dict(w=w, n=words[w]['n'], c=len(words[w]['loc']), loc='، '.join(words[w]['loc']), note=note(w)) for w in ws] for k, ws in T.items()},
          open('/home/claude/q/tables_all.json' if ALLQ else '/home/claude/q/tables.json', 'w'), ensure_ascii=False)
print('unique words', len(words))
