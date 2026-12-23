"""Builds every table sheet in the same order the app shows (قواعد الترتيب في الفهرس)."""
import json, re, sys, openpyxl
from openpyxl.styles import Font
b = open('/home/claude/mujam/build.py').read()
G = eval(re.search(r'GROUPS=(\[.*?\])\nCOL', b, re.S).group(1))
PR = set(G[-1][1]); TF = {'تنوين بالفتح', 'تنوين بالفتح مع شدة'}; LAM = {'لام قمرية', 'لام شمسية'}
MADD = {'مد بالألف','ألف لينة قائمة — أسماء','ألف لينة قائمة — أفعال','ألف لينة قائمة — حروف','ألف لينة على صورة الياء — أسماء','ألف لينة على صورة الياء — أفعال','ألف لينة على صورة الياء — حروف','مد بالواو','مد بالياء','شدة وفتحة مع مد بالألف','شدة وكسرة مع مد بالياء','شدة وضمة مع مد بالواو'}
SH = {'فتحة وكسرة فقط', 'حركات قصيرة فيها ضمة أو غيرها'}
L = lambda ch: '\u0621' <= ch <= '\u064a' or ch == '\u0671'
V = ['فتحة', 'كسرة', 'ضمة', 'أخرى']
TMV = ['فتحة', 'كسرة', 'ضمة', 'تنوين بالفتح', 'تنوين بالكسر', 'تنوين بالضم', 'أخرى']
def VR(w):
    i = 0
    while i < len(w) and not L(w[i]): i += 1
    if i < len(w) and w[i] == '\u0671': return 3
    m = ''; i += 1
    while i < len(w) and not (L(w[i]) or w[i] == ' '): m += w[i]; i += 1
    return 0 if re.search('[\u064e\u064b\u0657]', m) else 1 if re.search('[\u0650\u064d\u0656]', m) else 2 if re.search('[\u064f\u064c\u065e]', m) else 3
def grp(c, e):
    n = e['n']
    if c in PR: return max(5, min(n, 9))
    if c in TF: return e.get('tg', 0) * 100 + min(n, 6)
    if c == 'التاء المربوطة': return min(n, 6) * 10 + e.get('tm', 0)
    if c in LAM: return min(n, 6) * 10 + e.get('lv', 0)
    if c == 'مقطع ساكن': return min(n, 6) * 1000 + min(e.get('sp', 9), 9) * 100 + e.get('lv', 0) * 10 + e.get('sa', 3)
    return min(n, 6)
def key(c, ie):
    i, e = ie
    if c == 'مقطع ساكن': return (e.get('sg', '9'), e.get('so', ''), i)
    return (grp(c, e), e.get('pt', ''), e.get('kl', ''), e.get('tl', 0), e.get('ms', 0), e.get('mp', 0), e.get('lc', 0), e.get('sa', 0), VR(e['w']), e.get('ak', ''), i)
lab = lambda n: 'من حرف واحد' if n == 1 else 'من حرفين' if n == 2 else f'من {n} أحرف' if n < 6 else '٦ أحرف فأكثر'
def raw(w):
    out = ''; i = 0
    while i < len(w):
        if not L(w[i]): i += 1; continue
        j = i + 1; m = ''
        while j < len(w) and not L(w[j]): m += w[j]; j += 1
        out += '0' if '\u064e' in m else '1' if '\u0650' in m else '2' if '\u064f' in m else '3'; i = j
    return out
ABC = 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'
for src, dst in [('/home/claude/q/tables.json', '/home/claude/q/jz-all.xlsx'), ('/home/claude/q/tables_all.json', '/home/claude/q/all-all.xlsx')]:
    T = json.load(open(src)); wb = openpyxl.Workbook(); wb.remove(wb.active)
    for _, cs in G:
        for c in cs:
            if isinstance(c, list): continue
            ws = wb.create_sheet(c); ws.sheet_view.rightToLeft = True
            E = [e for _, e in sorted(enumerate(T[c]), key=lambda ie: key(c, ie))]
            if c in PR:
                ws.append(['الكلمتان (تُقرآن موصولتين)', 'عدد الحروف', 'مرات الورود', 'المواضع'])
                for e in E: ws.append([e['w'], e['n'], e['c'], e['loc']])
                W = [26, 11, 12, 60]
            else:
                ex = []
                if c in MADD: ex = ['موضع المد (رقم الحرف)']
                elif c in TF: ex = ['ألف التنوين', 'الحرف المنوّن']
                elif c.startswith('تنوين'): ex = ['الحرف المنوّن']
                elif c == 'التاء المربوطة': ex = ['حركة التاء المربوطة']
                elif c in LAM: ex = ['الحرف بعد اللام']
                elif c == 'مقطع ساكن': ex = ['الوزن الصوتي (عنوان المجموعة)', 'الحرف المساعد', 'الحرف الساكن']
                elif c in SH: ex = ['حركات الحروف بالترتيب']
                ws.append(['الكلمة', 'عدد الحروف', 'الفئة', 'مرات الورود', 'المواضع', 'ملاحظة'] + ex)
                for e in E:
                    note = e.get('note') or ('لا يُهجّى: يُقرأ صوتًا واحدًا' if c == 'لفظ الجلالة' else None)
                    tlc = ABC[e['tl'] - 1] if 0 < e.get('tl', 0) <= len(ABC) else None
                    if c in MADD: x = [e['mp'] if e['mp'] < 99 else None]
                    elif c in TF: x = ['تلحقها' if e['tg'] == 0 else 'لا تلحقها', tlc]
                    elif c.startswith('تنوين'): x = [tlc]
                    elif c == 'التاء المربوطة': x = [TMV[e['tm']]]
                    elif c in LAM: x = [['مفتوح', 'مكسور', 'مضموم', 'أخرى'][e['lv']]]
                    elif c == 'مقطع ساكن':
                        hp = int(e.get('so', '0|')[0])
                        x = [e.get('sl'), ['', 'الواو', 'الفاء', 'الباء', 'الكاف', 'اللام'][hp] or None,
                             ABC[e['lc'] - 1] if 0 < e.get('lc', 0) <= len(ABC) else None]
                    elif c in SH: x = [' · '.join(V[int(d)] for d in raw(e['w']))]
                    else: x = []
                    ws.append([e['w'], e['n'], lab(e['n']), e['c'], e['loc'], note] + x)
                W = [18, 11, 14, 12, 60, 30, 40 if c == 'مقطع ساكن' else 16, 12, 12, 12]
            for cell in ws[1]: cell.font = Font(bold=True)
            for col, wd in zip('ABCDEFGHIJ', W): ws.column_dimensions[col].width = wd
            ws.freeze_panes = 'A2'
    wb.save(dst); print(dst, len(wb.sheetnames))
