import re, json, collections, sys
sys.path.insert(0,'.')
from pages import R, verses, SNAME
from engine import page_items
DIAC = re.compile('[\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
LET = {'الهمزة':'ء','الباء':'ب','التاء':'ت','الثاء':'ث','الجيم':'ج','الحاء':'ح','الخاء':'خ','الدال':'د','الذال':'ذ','الراء':'ر','الزاي':'ز','السين':'س','الشين':'ش','الصاد':'ص','الضاد':'ض','الطاء':'ط','الظاء':'ظ','العين':'ع','الغين':'غ','الفاء':'ف','القاف':'ق','الكاف':'ك','اللام':'ل','الميم':'م','النون':'ن','الهاء':'ه','الواو':'و','الياء':'ي'}
PAT = [  # (category, regex) order matters
 ('الإقلاب', r'منقلب'), ('الإدغام بغير غنة', r'بغير\s*غنة'), ('اللام الشمسية', r'لام\s*شمسية'), ('اللام القمرية', r'لام\s*قمرية'),
 ('الإخفاء الشفوي', r'ميم\s*ساكنة\s*مخفا'), ('الإخفاء', r'مخف'), ('الإظهار الشفوي', r'ميم\s*ساكنة\s*مظهر'), ('الإظهار', r'مظهر\S*\s*قبل'),
 ('الإدغام بغنة', r'(?:نون\s*ساكنة|تنوين)[^/]{0,25}مدغم'), ('الإدغام المتماثل', r'ميم\s*ساكنة\s*مدغم'), ('إدغام آخر', r'ساكنة\s*مدغم'),
 ('الميم والنون المشددتان', r'شدة\s*و\S*\s*بغنة'), ('القلقلة', r'مقل?قل|مقلقة'), ('المد المتصل', r'متصل'), ('المد المنفصل', r'منفصل'),
 ('المد العارض للسكون', r'عارض'), ('مد اللين', r'لين'), ('المد اللازم', r'لازم'), ('مد الصلة', r'صلة'), ('مد العوض', r'عوض'),
 ('مد البدل', r'مد\s*بدل'), ('مد التمكين', r'تمكين'), ('المد الطبيعي', r'طبي\S*'), ('همزة الوصل', r'همزة\s*وصل'), ('صفر مستدير', r'مستدير'), ('صفر مستطيل', r'مستطيل'),
 ('لفظ الجلالة', r'لفظ\s*الجلالة')]
def ocr_items(p):
    t = DIAC.sub('', open(f'/home/claude/mushaf/mg/o{p}.txt').read()).replace('\n', ' ')
    parts = re.split(r'[/|]|\)\s*:|»\s*:|\):|»:|\d\s*:', t)
    out = []
    for part in parts:
        used = []
        for cat, rx in PAT:
            for m in re.finditer(rx, part):
                if any(a <= m.start() < b for a, b in used): continue
                win = part[m.start():m.start()+60]
                if cat == 'الإدغام بغنة' and re.search(r'[بيف]\S*ير\s*غنة|بغظثير', win): continue
                if cat == 'الإخفاء' and re.search(r'منقل', part[max(0,m.start()-30):m.start()+5]): continue
                used.append((m.start(), m.end()))
                nxt = re.search(r'(?:عند|في|قبل)\s+(ال\S+)', part[m.start():m.start()+40])
                out.append((cat, LET.get(nxt.group(1)) if nxt else None, part.strip()[:90]))
    return out
rows = []; summary = collections.Counter(); hit = collections.Counter()
EQ = {'الإدغام بغنة': {'الإدغام بغنة', 'اللام الشمسية'}, 'إدغام آخر': {'إدغام المتماثلين','إدغام المتجانسين','إدغام المتقاربين','الإدغام المتماثل','اللام الشمسية'}, 'القلقلة': {'القلقلة','القلقلة الكبرى'}}
for p in R:
    notes = [n for pp in (p-1, p, p+1) if pp in R for n in page_items(verses(pp))[0]]
    eng = collections.Counter(n['cat'] for n in notes)
    engk = collections.Counter((n['cat'], re.search(r'(?:عند|في|قبل) (ال\S+)', n['note']).group(1) if re.search(r'(?:عند|في|قبل) (ال\S+)', n['note']) else None) for n in notes)
    used = collections.Counter()
    for cat, nl, txt in ocr_items(p):
        cats = EQ.get(cat, {cat})
        ok = False
        for c in cats:
            if nl:
                key = (c, [k for k, v in LET.items() if v == nl][0])
                if engk[key] - used[key] > 0: used[key] += 1; ok = True; break
            else:
                if eng[c] - used[(c, '*')] > 0: used[(c, '*')] += 1; ok = True; break
        if cat == 'المد العارض للسكون' and 'تمكين' in txt: continue
        summary[cat] += 1; hit[cat] += ok
        rows.append(dict(page=p, cat=cat, next=nl, ok=ok, ocr=txt))
json.dump(rows, open('cmp.json', 'w'), ensure_ascii=False, indent=0)
tot = sum(summary.values()); h = sum(hit.values())
print('margin rule mentions found by OCR:', tot, 'matched by engine:', h)
for c, n in summary.most_common(): print(f'{c}: {hit[c]}/{n}')
