# معجم الرسم العثماني — يستخرج مواضع الفروق بين الرسم العثماني والإملائي من القرآن كله
import json,re,sys,os,difflib
q=json.load(open('/home/claude/q/package/dist/quran.json'))
WORDS=[]
for su in q:
    for v in su['verses']:
        ws=[w for w in re.sub('[\u06d6-\u06dc\u06de\u06e9]','',v['text']).split() if re.search('[\u0621-\u064a\u0671]',w)]
        raw=[w for w in v['text'].split() if re.search('[\u0621-\u064a\u0671]',w)]
        for i,w in enumerate(ws): WORDS.append((su['id'],v['id'],i+1,w,ws,raw[i]))
MK='\u064b-\u065f\u0670\u06d6-\u06ed\u0640'
V='[\u064b-\u0650\u0656\u0657\u065e]'
def sk(w): return re.sub(f'[{MK}]','',w).replace('ٱ','ا')
EXC=re.compile(r'^(و|ف|ب|ل|ك|أ|أف)?(ه?ذ(ا|ه|ان|ين)|هؤلا|ذلك|لكن|الرحمن|رحمن|إله|أولئ|أولا|ه?كذا)')
def vowel(seg):
    for c,n in (('\u0650','k'),('\u064f','d'),('\u064e','f')):
        if c in seg: return n
    return 's'
def hseat(m,u):
    pre=u[:m.start()]; v=m.group(1); post=u[m.end():]
    pl=re.findall(f'([\u0621-\u064a])([^\u0621-\u064a]*)$',pre)
    pL,pv=(pl[0][0],vowel(pl[0][1])) if pl else ('',  's')
    ov=vowel(v)
    if pL in 'يى': return 'ئ'+v
    if ov=='f' and (post[:1] in ('ا','\u0670')): return 'آ'+(v.replace('\u064e',''))
    if pL=='ا': return {'k':'ئ','d':'ؤ'}.get(ov,'ء')+v
    if pL=='و' and pv=='s': return 'ء'+v
    if 'k' in (ov,pv): return 'ئ'+v
    if 'd' in (ov,pv): return 'ؤ'+v
    return 'أ'+v
def imla(w):
    u=w.replace('ٱ','ا').replace('\u06e1','\u0652Z')          # Z marks a real sukun for now
    u=re.sub(r'^([وف]?)(يَ|هَ)\u0640?\u0670\u0653?',r'\1\2ا ',u)  # يا / ها مفصولة
    if EXC.match(sk(w)): u=u.replace('\u0670','')
    u=re.sub('و\u0670','ا',u)
    u=re.sub('ى\u0670(?=[\u0621-\u064a\u0640])','ا',u); u=u.replace('ى\u0670','ى')
    u=re.sub('ا\u0653?ي\u0655(\u0650)','اء\\1',u)
    if re.search('ؤ'+V+'?ا\u0652$',u):
        u=re.sub('ؤ('+V+'?)ا\u0652$',('ء' if re.search('[ا\u0670]\u0653?ؤ'+V+'?ا\u0652$',u) else 'أ')+r'\1',u)
    u=re.sub('ص([\u064b-\u0652Z]*)\u06dc',r'س\1',u)
    # حروف عليها صفر مستدير: ما يبقى في الإملاء وما يُحذف
    u=re.sub('(و[\u064b-\u0653\u06e5Z]*)ا\u0652(?![Z\u0621-\u064a])',r'\1ا',u)
    u=re.sub('لَإِيْ(?=ه)','لَئِ',u)    # ألف واو الجماعة وما يشبهها
    if 'أول' in sk(w): u=re.sub('أ(\u064f?)و\u0652',r'أ\1و',u)                 # أولئك، أولو
    u=re.sub('م(\u0650?)ا\u0652(?=[\u0626\u0640])',r'م\1ا',u)        # مائة
    u=re.sub('[\u0621-\u064a]\u0652(?!Z)','',u)
    u=u.replace('Z','')
    u=re.sub('(ه[\u064e-\u0650]?)[\u06e5\u06e6]','\\1',u)
    u=u.replace('\u06e5','و').replace('\u06e6','ي').replace('\u06e7','ي').replace('\u06e8','ن')
    u=re.sub('ءَا','آ',u); u=re.sub('ءَ\u0670','آ',u)
    while '\u0640\u0654' in u:
        m=re.search('\u0640\u0654('+V+'?)(\u0670|\u06e2)?',u)
        seat=hseat(m,u)
        if seat.startswith('آ'):
            rest=u[m.end():]
            if m.group(2)=='\u0670': pass
            elif rest[:1]=='ا': rest=rest[1:]
            u=u[:m.start()]+seat+rest
        else: u=u[:m.start()]+seat+u[m.end():]
    u=u.replace('\u0670','ا')
    u=re.sub('[\u06e0-\u06ed\u0653\u0640\u0654\u0655]','',u)
    u=u.replace('\u0657','\u064b').replace('\u065e','\u064c').replace('\u0656','\u064d')
    return u
def prev_letter(w,i):
    for j in range(i-1,-1,-1):
        if re.match('[\u0621-\u064a\u0671]',w[j]): return w[j]
    return ''
TSX={'رحمت','نعمت','امرأت','سنت','لعنت','معصيت','كلمت','بقيت','قرت','فطرت','شجرت','جنت','ابنت'}
CUT={('حيث','ما'):'حَيْثُمَا',('أن','لا'):'أَلَّا',('عن','ما'):'عَمَّا',('من','ما'):'مِمَّا',('أم','من'):'أَمَّنْ',('إن','ما'):'إِمَّا',('لكي','لا'):'لِكَيْلَا',('في','ما'):'فِيمَا',('بئس','ما'):'بِئْسَمَا',('فمال','هؤلاء'):'فَمَا لِهَؤُلَاءِ',('مال','هذا'):'مَا لِهَذَا',('فمال','الذين'):'فَمَا لِلَّذِينَ'}
R={}
def add(key,s,a,i,w,note,w2=None,im=None):
    R.setdefault(key,[]).append([s,a,i,w,w2,im or imla(w),note])
for s,a,i,w,ws,raw in WORDS:
    S=sk(w); nxt=ws[i] if i<len(ws) else None
    if re.search('(?<![وى])\u0670',w) and not EXC.match(S): add('hA',s,a,i,w,'ألف محذوفة من الرسم وتُنطق، ودلّت عليها ألف صغيرة')
    for m in re.finditer('\u06e5',w):
        if prev_letter(w,m.start())!='ه': add('hW',s,a,i,w,'واو محذوفة من الرسم وتُنطق، ودلّت عليها واو صغيرة');break
    for m in re.finditer('[\u06e6\u06e7]',w):
        if prev_letter(w,m.start())!='ه': add('hY',s,a,i,w,'ياء محذوفة من الرسم وتُنطق، ودلّت عليها ياء صغيرة');break
    if re.match(r'^([وف]?[بل]?)اليل',S) or re.search('ال\u0651'+V+'?\u0640?\u0670',w) or re.match(r'^[وف]?ٱلَّذَ',w):
        add('hL',s,a,i,w,'لام محذوفة من الرسم تُنطق مشددة، ويكتبها الإملاء بلامين',im=imla(w).replace('ال','الل',1))
    if '\u06e8' in w: add('hN',s,a,i,w,'نون محذوفة من الرسم وتُنطق، ودلّت عليها نون صغيرة')
    zs=[(m.group(1),m.start()) for m in re.finditer('([\u0621-\u064a])\u0652',w)]
    if zs:
        L,p=zs[0]; last=not re.search('[\u0621-\u064a]',w[p+2:])
        if L=='ا' and prev_letter(w,p)=='و' and last: add('z0',s,a,i,w,'ألف بعد واو الجمع ونحوها: تُكتب في الرسمين ولا تُنطق')
        elif L=='و' and re.match(r'^[وف]?(يا?)?[ل]?أول',S): add('z0',s,a,i,w,'واو تُكتب في الرسمين ولا تُنطق')
        elif L=='ا' and re.match(r'^[وفبل]*مائ',S): add('z0',s,a,i,w,'ألف تُكتب في «مائة» ولا تُنطق')
        elif L=='ا' and prev_letter(w,p)=='ؤ' and last: pass
        elif L=='ا': add('zA',s,a,i,w,'ألف زائدة في الرسم لا تُنطق، ولا تُكتب في الإملاء')
        elif L=='و': add('zW',s,a,i,w,'واو زائدة في الرسم لا تُنطق، ولا تُكتب في الإملاء')
        elif L=='ي': add('zY',s,a,i,w,'ياء زائدة في الرسم لا تُنطق، ولا تُكتب في الإملاء')
    if '\u06e0' in w: add('z1',s,a,i,w,'ألف عليها صفر مستطيل: تثبت في الوقف وتسقط في الوصل')
    if 'و\u0670' in w: add('bW',s,a,i,w,'ألف رُسمت واوًا، وتُنطق ألفًا')
    if re.search('ى\u0670(?=[\u0621-\u064a\u0640])',w): add('bY',s,a,i,w,'ألف رُسمت ياءً في وسط الكلمة، وتُنطق ألفًا')
    if re.search('ؤ'+V+'?ا\u0652$',w): add('bHW',s,a,i,w,'همزة رُسمت على واو وبعدها ألف زائدة')
    if re.search('ا\u0653?ي\u0655\u0650',w): add('bHY',s,a,i,w,'همزة بعد ألف رُسمت على ياء')
    if re.search('ص[\u064b-\u0652\u06e1]*\u06dc',raw):
        wd=re.sub('[\u06d6-\u06db\u06de\u06e9]','',raw)
        add('bS',s,a,i,wd,'رُسمت صادًا وفوقها سين صغيرة' + ('، ويجوز فيها لحفص السين والصاد' if 'مصيطر' in S else '، وتُقرأ بالسين لحفص'),im=imla(w).replace('ص','س',1))
    b=re.sub(r'^[وف]?[بل]?','',S)
    if (S in TSX or b in TSX) and not re.search('\u0670\\S?ت',w) and not re.search('ت\u06e1$',w):
        im=re.sub('ت('+V+'?)$',r'ة\1',imla(w)); add('bT',s,a,i,w,'تاء التأنيث رُسمت مبسوطة، ويكتبها الإملاء مربوطة',im=im)
    if nxt:
        P=(S,sk(nxt)); pre=re.match(r'^[وف]?',S).group(0) if P not in CUT else ''
        PP=(S[len(pre):],P[1])
        if PP in CUT and not (PP==('أن','لا') and '\u0651' not in nxt):
            add('qC',s,a,i,w,'كلمتان رُسمتا مقطوعتين، ويصلهما الإملاء',w2=nxt,im=(imla(w)[:len(pre)*2] if pre else '')+('إِنَّمَا' if PP==('إن','ما') and '\u0651' in w else CUT[PP]))
    if S=='يبنؤم' or S.startswith('ويكأن') or S=='ألن':
        im={'يبنؤم':'يَا ابْنَ أُمَّ','ألن':'أَنْ لَنْ'}.get(S) or ('وَيْ كَأَنَّ'+('هُ' if S.endswith('ه') else ''))
        add('qW',s,a,i,w,'كلمتان رُسمتا موصولتين، ويفصلهما الإملاء',im=im)
    if re.search('ءَ[ا\u0670]',w): add('mA',s,a,i,w,'همزة مفتوحة بعدها ألف: تُرسم «ءا» ويكتبها الإملاء «آ»')
    if '\u0640\u0654' in w: add('mK',s,a,i,w,'همزة رُسمت بلا كرسي، ويكتبها الإملاء على كرسيها')
json.dump(R,open('/home/claude/rasm/rs_raw.json','w'),ensure_ascii=False)
if __name__=='__main__':
    import random;random.seed(3)
    for k,v in R.items():
        print('\n##',k,len(v))
        for x in random.sample(v,min(8,len(v))): print('  ',x[3],(x[4] or ''),'←',x[5])
