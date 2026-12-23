# Automatic tajweed notes in the margin style of Mushaf al-Tahajji (Hafs, Uthmani text).
# Wasl is the default; every ayah end is treated as a stop (waqf).
import json, re, sys

NAMES = {'ء':'همزة','أ':'همزة','إ':'همزة','ؤ':'همزة','ئ':'همزة','ا':'ألف','ٱ':'همزة وصل','ب':'باء','ت':'تاء','ث':'ثاء',
 'ج':'جيم','ح':'حاء','خ':'خاء','د':'دال','ذ':'ذال','ر':'راء','ز':'زاي','س':'سين','ش':'شين','ص':'صاد','ض':'ضاد',
 'ط':'طاء','ظ':'ظاء','ع':'عين','غ':'غين','ف':'فاء','ق':'قاف','ك':'كاف','ل':'لام','م':'ميم','ن':'نون','ه':'هاء',
 'و':'واو','ي':'ياء','ى':'ألف','ة':'تاء'}
DEF = lambda l: ('ال' + NAMES[l]) if NAMES[l] not in ('همزة وصل',) else NAMES[l]
FAT, KAS, DAM = '\u064e', '\u0650', '\u064f'
SUK = {'\u0652', '\u06e1'}; SHD = '\u0651'
TAN = {'\u064b':'فتح','\u0657':'فتح','\u064c':'ضم','\u065e':'ضم','\u064d':'كسر','\u0656':'كسر'}
DAG = '\u0670'; MADDAH = '\u0653'; SW, SY = '\u06e5', '\u06e6'
ZERO_ROUND, ZERO_RECT = '\u06df', '\u06e0'; IQLAB = {'\u06e2', '\u06ed'}
WAQF = set('\u06d6\u06d7\u06d8\u06d9\u06da\u06db\u06dc\u06de\u06e9')
HALQ = set('ءأإؤئهعحغخ'); QALQ = set('قطبجد'); SHAMS = set('تثدذرزسشصضطظلن')
VADJ = {FAT:'المفتوحة', KAS:'المكسورة', DAM:'المضمومة'}
VNOUN = {FAT:'فتحة', KAS:'كسرة', DAM:'ضمة'}
MAD_ANY = 'اأإآ ٱ'

def isbase(c): return ('\u0621' <= c <= '\u064a' and c != '\u0640') or c == '\u0671'

class U:  # one letter with its marks
    def __init__(s, l, m, w, a): s.l, s.m, s.w, s.a = l, m, w, a
    @property
    def vowel(s):
        for v in (FAT, KAS, DAM):
            if v in s.m: return v
        return None
    @property
    def tan(s):
        for t in TAN:
            if t in s.m: return TAN[t]
        return None
    shd = property(lambda s: SHD in s.m)
    suk = property(lambda s: bool(SUK & set(s.m)))
    silent = property(lambda s: ZERO_ROUND in s.m or (s.l in 'اوي' and '\u0652' in s.m))
    txt = property(lambda s: s.l + ''.join(s.m))

def units(text, ayah, w0):
    out = []
    for wi, word in enumerate(text.split()):
        cur = []
        for c in word:
            if c in WAQF: continue
            if isbase(c): cur.append(U(c, [], w0 + wi, ayah))
            elif c == '\u0640': cur.append(U('ـ', [], w0 + wi, ayah))
            elif cur: cur[-1].m.append(c)
        fixed = []
        for u in cur:  # tatweel carries a small hamza or dagger alif in this encoding
            if u.l == 'ـ':
                if '\u0654' in u.m: u.l = 'ء'; u.m = [x for x in u.m if x != '\u0654']; fixed.append(u)
                elif fixed: fixed[-1].m += u.m
            else: fixed.append(u)
        out.append(fixed)
    return out

def page_items(verses):
    """verses: list of (sura, ayah, text). Returns list of notes."""
    words, wtext, meta = [], [], []
    for s, a, t in verses:
        ws = units(t, a, len(words))
        for k, w in enumerate(ws):
            words.append(w); wtext.append(''.join(u.txt for u in w))
            meta.append((s, a, k == len(ws) - 1))
    flat = [(wi, i) for wi, w in enumerate(words) for i in range(len(w))]
    pos = {p: n for n, p in enumerate(flat)}
    U_ = lambda p: words[p[0]][p[1]]
    notes = []
    def add(p, cat, sent, seg):
        wi = p[0]; s, a, _ = meta[wi]
        if cat.startswith('المد') or cat in ('مد البدل',) :
            u = U_(p)
            if DAG in u.m: seg = u.txt
        notes.append(dict(sura=s, ayah=a, word=wtext[wi], cat=cat, note=sent, seg=seg, wi=wi))
    def stop_after(p):  # is this letter the last pronounced one before an ayah-end stop?
        wi, i = p
        rest = [u for u in words[wi][i+1:] if not u.silent and not (u.l in 'اى' and not u.m)]
        return meta[wi][2] and not rest
    def nxt(p):  # next pronounced letter, crossing word boundaries in wasl (not across an ayah end)
        n = pos[p] + 1
        while n < len(flat):
            q = flat[n]; u = U_(q)
            if q[0] != p[0] and meta[p[0]][2]: return None
            if u.silent or (u.l in 'اى' and not u.m and q[0] == p[0]) or (u.l == ZERO_RECT):
                n += 1; continue
            if u.l == 'ا' and not u.m and q[0] == p[0]: n += 1; continue
            return q
        return None
    def seg(p, q=None):
        wi, i = p; w = words[wi]
        st = i - 1 if i > 0 and not w[i-1].silent else i
        s = ''.join(u.txt for u in w[st:i+1])
        if q:
            if q[0] != wi: s += ''.join(x.txt for x in w[i+1:]) + ' '
            mid = words[q[0]][(0 if q[0] != wi else i+1):q[1]]
            s += ''.join(u.txt for u in mid) + U_(q).txt
        return s
    def vad(u): return VADJ.get(u.vowel, '') or (f'المنونة بال{u.tan}' if u.tan else '')

    for wi, w in enumerate(words):
        for i, u in enumerate(w):
            p = (wi, i); L = u.l
            if u.silent:
                add(p, 'صفر مستدير', f'{NAMES.get(L,L)} صفر مستدير لا تنطق', u.txt); continue
            if ZERO_RECT in u.m:
                add(p, 'صفر مستطيل', f'{NAMES.get(L,L)} صفر مستطيل يثبت وقفًا ويسقط وصلًا', u.txt); continue
            # hamzat wasl and the definite article
            if L == 'ٱ':
                first = i == 0
                if first:
                    third = w[2] if len(w) > 2 else None
                    start = 'أَ' if (len(w) > 1 and w[1].l == 'ل') else ('أُ' if third is not None and third.vowel == DAM else 'إِ')
                    add(p, 'همزة الوصل', f'همزة وصل تسقط وصلًا نبدأ بها {start}', u.txt)
                else:
                    add(p, 'همزة الوصل', 'همزة وصل تسقط وصلًا', u.txt)
                if len(w) > i + 2 and w[i+1].l == 'ل' and not (w[i+1].shd or w[i+1].vowel):
                    nl = w[i+2]
                    if 'لله' in wtext[wi].replace('\u0651','').replace('\u064e','').replace('\u064f','').replace('\u0650','') and wi is not None and nl.l == 'ل':
                        pass
                    elif nl.shd and nl.l in SHAMS:
                        gh = ' بغنة حركتين' if nl.l in 'نم' else ''
                        add((wi, i+1), 'اللام الشمسية', f'لام شمسية مدغمة في {DEF(nl.l)} {vad(nl)}{gh}', u.txt + w[i+1].txt + nl.txt)
                    elif w[i+1].suk:
                        add((wi, i+1), 'اللام القمرية', 'لام قمرية مظهرة', u.txt + w[i+1].txt + nl.txt)
                continue
            if L == 'ل' and u.shd and i + 1 < len(w) and w[i+1].l == 'ه' and i >= 1 and w[i-1].l == 'ل' and (i == 2 and w[0].l in 'ٱ' or i == 1):
                pw = None
                if i == 2 and wi > 0 and not meta[wi-1][2]:
                    pw = words[wi-1][-1]
                elif i == 1 and w[0].l == 'ل':
                    pw = w[0]
                k = (pw.vowel if pw is not None else None)
                if pw is not None and (SW in pw.m or SY in pw.m): k = KAS if SY in pw.m else DAM
                if pw is not None and pw.l in 'اوى' and not pw.vowel: k = FAT
                if pw is not None and pw.l == 'ي' and not pw.vowel: k = KAS
                add(p, 'لفظ الجلالة', 'لفظ الجلالة مرقق بعد كسر' if k == KAS else 'لفظ الجلالة مفخم', u.txt)
            q = nxt(p); n = U_(q) if q else None
            stop = stop_after(p)
            # noon sakinah and tanween
            is_ns = L == 'ن' and not u.vowel and not u.shd and not u.tan and not u.silent
            if (is_ns or u.tan) and n is not None and not stop and n.l != 'ٱ':
                subj = 'نون ساكنة' if is_ns else f'{NAMES[L]} تنوين بال{u.tan}'
                g = 'ة' if is_ns else ''
                adj = vad(n)
                if is_ns and q[0] == wi and n.l in 'يو':
                    pass  # izhar mutlaq inside a word (دنيا، صنوان)
                elif n.l in HALQ:
                    add(p, 'الإظهار', f'{subj} مظهر{g} قبل {DEF(n.l)} {adj}', seg(p, q))
                elif n.l == 'ب' or IQLAB & set(u.m):
                    add(p, 'الإقلاب', f'{subj} منقلب{g} لميم مخفاة عند {DEF(n.l)} {adj} بغنة حركتين', seg(p, q))
                elif n.l in 'ينمو':
                    add(p, 'الإدغام بغنة', f'{subj} مدغم{g} في {DEF(n.l)} {adj} بغنة حركتين', seg(p, q))
                elif n.l in 'لر':
                    add(p, 'الإدغام بغير غنة', f'{subj} مدغم{g} في {DEF(n.l)} {adj} بغير غنة', seg(p, q))
                else:
                    add(p, 'الإخفاء', f'{subj} مخفا{"ة" if is_ns else ""} عند {DEF(n.l)} {adj} بغنة حركتين'.replace('مخفا ', 'مُخفَى '), seg(p, q))
            # meem sakinah
            elif L == 'م' and not u.vowel and not u.shd and n is not None and not stop:
                if n.l == 'ب': add(p, 'الإخفاء الشفوي', f'ميم ساكنة مخفاة عند الباء {vad(n)} بغنة حركتين', seg(p, q))
                elif n.l == 'م': add(p, 'الإدغام المتماثل', f'ميم ساكنة مدغمة في الميم {vad(n)} بغنة حركتين', seg(p, q))
                elif n.l != 'ٱ': add(p, 'الإظهار الشفوي', 'ميم ساكنة مظهرة', seg(p, q))
            # mushaddad noon / meem
            shamsi_nm = i >= 2 and w[i-1].l == 'ل' and w[i-2].l == 'ٱ' and not w[i-1].m
            if L in 'نم' and u.shd and not shamsi_nm:
                v = VNOUN.get(u.vowel, '')
                add(p, 'الميم والنون المشددتان', f'{NAMES[L]} شدة و{v} بغنة حركتين', seg(p))
            # qalqalah
            if L in QALQ:
                if stop and u.shd:
                    add(p, 'القلقلة الكبرى', f'{NAMES[L]} حرف مشدد موقوف عليه مع القلقلة', seg(p))
                elif stop and u.tan != 'فتح':
                    add(p, 'القلقلة', f'{NAMES[L]} ساكنة مقلقلة' + ('' if u.suk else ' عند الوقف'), seg(p))
                elif u.suk or (not u.vowel and not u.shd and not u.tan and i > 0):
                    if not (n is not None and n.shd and q[0] != wi):  # sakin merged into next word
                        add(p, 'القلقلة', f'{NAMES[L]} ساكنة مقلقلة', seg(p))
            # idgham of two letters (same, close, related)
            if L == 'ل' and not u.m and i >= 1 and w[i-1].l == 'ل' and i + 1 < len(w) and w[i+1].shd and w[i+1].l in SHAMS:
                nl = w[i+1]; gh = ' بغنة حركتين' if nl.l in 'نم' else ''
                add(p, 'اللام الشمسية', f'لام شمسية مدغمة في {DEF(nl.l)} {vad(nl)}{gh}', seg(p) + nl.txt)
                continue
            art = L == 'ل' and i >= 1 and w[i-1].l == 'ٱ'
            if L not in 'نم' and (u.suk or (not u.vowel and not u.shd and not u.tan and L not in 'اوىي' + 'ٱ')) and n is not None and n.shd and not art:
                kind = 'المتماثلين' if L == n.l else ('المتجانسين' if {L, n.l} in ({'د','ت'},{'ت','ط'},{'ذ','ظ'},{'ث','ذ'},{'ب','م'}) else 'المتقاربين')
                add(p, 'إدغام ' + kind, f'{NAMES[L]} ساكنة مدغمة في {DEF(n.l)} {vad(n)}', seg(p, q))
            # madd
            prev = w[i-1] if i else None
            maddA = (L in 'اى' and not u.m and prev is not None and prev.vowel == FAT) or (DAG in u.m) or L == 'آ'
            maddW = L == 'و' and not u.vowel and not u.suk and not u.shd and prev is not None and prev.vowel == DAM and not u.m
            maddY = L == 'ي' and not u.vowel and not u.suk and not u.shd and prev is not None and prev.vowel == KAS and not u.m
            if L in 'اوي' and MADDAH in u.m and prev is not None: maddA, maddW, maddY = L == 'ا', L == 'و', L == 'ي'
            hostA = DAG in u.m
            if maddA or maddW or maddY:
                nm = 'ألف' if maddA else ('واو' if maddW else 'ياء')
                hp = (L in 'ءأإؤئ') if hostA else (prev.l in 'ءأإؤئ' if prev is not None else False)
                after = [x for x in w[i+1:] if not x.silent]
                nexth = after[0] if after else None
                if L == 'آ' and i == 0:
                    add(p, 'مد البدل', 'ألف مد بدل حركتان', seg(p))
                elif MADDAH in u.m or L == 'آ':
                    if nexth is not None and nexth.l in 'ءأإؤئ':
                        add(p, 'المد المتصل', f'{nm} مد متصل واجب أربع أو خمس حركات', seg(p))
                    elif nexth is not None and (nexth.shd or nexth.suk):
                        add(p, 'المد اللازم', f'{nm} مد لازم كلمي مثقل ست حركات', seg(p))
                    elif nexth is None:
                        add(p, 'المد المنفصل', f'{nm} مد منفصل جائز اثنان أو أربع أو خمس حركات', seg(p))
                    else:
                        add(p, 'المد المتصل', f'{nm} مد متصل واجب أربع أو خمس حركات', seg(p))
                elif maddY and prev.l == 'ي' and prev.shd:
                    tail = ' عارض للسكون جائز اثنان أو أربع أو ست حركات عند الوقف' if meta[wi][2] and len([x for x in after if not x.silent]) == 1 else ' حركتان'
                    add(p, 'مد التمكين', 'ياء مد تمكين' + tail, seg(p))
                elif meta[wi][2] and len([x for x in after if not x.silent]) == 1:
                    add(p, 'المد العارض للسكون', f'{nm} مد عارض للسكون جائز اثنان أو أربع أو ست حركات عند الوقف', seg(p))
                elif hp and not (L == 'آ'):
                    add(p, 'مد البدل', f'{nm} مد بدل حركتان', seg(p))
                else:
                    add(p, 'المد الطبيعي', f'{nm} مد طبيعي حركتان', seg(p))
            # leen at a stop
            if L in 'وي' and u.suk and prev is not None and prev.vowel == FAT and meta[wi][2] and len([x for x in w[i+1:] if not x.silent]) == 1:
                add(p, 'مد اللين', f'{NAMES[L]} مد لين جائز اثنان أو أربع أو ست حركات عند الوقف', seg(p))
            # silah on the pronoun haa
            if SW in u.m or SY in u.m:
                nm = 'واو' if SW in u.m else 'ياء'
                big = n is not None and n.l in 'ءأإؤئ' and not stop
                if not stop:
                    add(p, 'مد الصلة', f'{nm} مد صلة كبرى جائز أربع أو خمس حركات' if big else f'{nm} مد صلة صغرى حركتان', seg(p))
            # iwad at a stop
            if u.tan == 'فتح' and stop and L != 'ة':
                add(p, 'مد العوض', f'{NAMES[L]} تنوين بالفتح، ألف مد عوض حركتان عند الوقف', seg(p))
    return notes, wtext, meta
