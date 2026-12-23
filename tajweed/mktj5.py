import json,re
N=json.load(open('/tmp/tj_notes.json'))
NQ=json.load(open('/tmp/tjq_notes.json'))
for n in NQ: n['word']=n['raw']
NQ=[n for n in NQ if n['s']<78 or n['s']>114]  # Juz Amma is covered by page crops
WG=json.load(open('/tmp/allW.json'))
B=json.load(open('/home/claude/handoff/mushaf-altahajji/color/data/page_word_boxes.json'))
G={}
for pg,L in B.items():
    for b in L: G[b['k']]=(int(pg)-580,b)
NOTES=[];NI={}
def ni(s):
    if s not in NI: NI[s]=len(NOTES);NOTES.append(s)
    return NI[s]
MARKS=re.compile('[\u064b-\u065f\u0670\u06d6-\u06ed]')
TWO=0
def ex(n):
    global TWO
    p,b=G[n['k']];s,a,i=map(int,n['k'].split(':'))
    e=[s,a,i,p,round(b['x']),round(b['y']),round(b['w_']),round(b['h']),ni(n['note'])]
    two=(' ' in n['seg']) or n['cat']=='المد المنفصل' or (n['cat']=='مد الصلة' and 'كبرى' in n['note'])
    k2=f"{s}:{a}:{i+1}"
    if two and k2 in G:
        TWO+=1
        p2,b2=G[k2]
        if p2==p and b2['line']==b['line']:
            x0=round(b2['x']);e[6]=round(b['x']+b['w_'])-x0;e[4]=x0
        else:
            e+= [p2,round(b2['x']),round(b2['y']),round(b2['w_']),round(b2['h'])]
    return e
PRED=[]
def pick(f):
    PRED.append(f)
    out=[ex(n) for n in N if f(n)]
    out.sort(key=lambda e:(-e[0] if False else 0, [78,79,80,81,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100,101,102,103,104,105,106,107,108,109,110,111,112,113,114].index(e[0]) if e[0] in range(78,115) else 99, e[1], e[2]))
    return out
cat=lambda c:(lambda n:n['cat']==c)
isN=lambda n:n['note'].startswith('نون ساكنة')
def qpos(n):
    if n['cat']=='القلقلة الكبرى': return 'k'
    if 'عند الوقف' in n['note']: return 'w'
    base=MARKS.sub('',n['seg'])[:1]; w=MARKS.sub('',n['word'])
    return 'w' if w.endswith(base) else 's'
def wasl(n):
    w=n['word']
    if not w.startswith('ٱ'): return 'pre'
    if 'نبدأ بها إِ' in n['note']: return 'kas'
    if 'نبدأ بها أُ' in n['note']: return 'dam'
    return 'fat'
NT=lambda c:[{"t":"النون الساكنة","x":pick(lambda n:n['cat']==c and isN(n))},{"t":"التنوين","x":pick(lambda n:n['cat']==c and not isN(n))}]
T=[
 {"t":"أحكام النون الساكنة والتنوين","r":[
  {"t":"الإظهار","f":"نْ أو التنوين + (ء، هـ، ع، ح، غ، خ)","s":NT('الإظهار')},
  {"t":"الإدغام بغنة","f":"نْ أو التنوين + (ي، ن، م، و) يجمعها «ينمو»","s":NT('الإدغام بغنة')},
  {"t":"الإدغام بغير غنة","f":"نْ أو التنوين + (ل، ر)","s":NT('الإدغام بغير غنة')},
  {"t":"الإقلاب","f":"نْ أو التنوين + ب","s":NT('الإقلاب')},
  {"t":"الإخفاء","f":"نْ أو التنوين + باقي الحروف","s":NT('الإخفاء')}]},
 {"t":"أحكام الميم الساكنة","r":[
  {"t":"الإخفاء الشفوي","f":"مْ + ب","x":pick(cat('الإخفاء الشفوي'))},
  {"t":"الإدغام المتماثل","f":"مْ + م","x":pick(cat('الإدغام المتماثل'))},
  {"t":"الإظهار الشفوي","f":"مْ + باقي الحروف","x":pick(cat('الإظهار الشفوي'))}]},
 {"t":"أحكام المد","r":[
  {"t":"المد الطبيعي","g":"الأصلي","f":"حرف مد بلا همز ولا سكون بعده: حركتان","x":pick(cat('المد الطبيعي'))},
  {"t":"مد البدل","g":"الأصلي","f":"همز قبل حرف المد: حركتان","x":pick(cat('مد البدل'))},
  {"t":"مد العوض","g":"الأصلي","f":"تنوين الفتح عند الوقف: ألف حركتان","x":pick(cat('مد العوض'))},
  {"t":"مد التمكين","g":"الأصلي","f":"ياء مشددة مكسورة بعدها ياء مد","x":pick(cat('مد التمكين'))},
  {"t":"مد الصلة الصغرى","g":"الأصلي","f":"هاء الضمير بين متحركين وليس بعدها همز: حركتان","x":pick(lambda n:n['cat']=='مد الصلة' and 'صغرى' in n['note'])},
  {"t":"المد الحرفي الطبيعي","g":"الأصلي","f":"حروف «حي طهر» في فواتح السور: حركتان","x":pick(lambda n:False)},
  {"t":"المد المتصل","g":"الفرعي بسبب الهمز","f":"حرف مد بعده همز في الكلمة نفسها: واجب ٤ أو ٥ حركات","x":pick(cat('المد المتصل'))},
  {"t":"المد المنفصل","g":"الفرعي بسبب الهمز","f":"حرف مد آخر الكلمة وهمز أول التالية: جائز ٢ أو ٤ أو ٥","x":pick(cat('المد المنفصل'))},
  {"t":"مد الصلة الكبرى","g":"الفرعي بسبب الهمز","f":"هاء الضمير بين متحركين وبعدها همز: ٤ أو ٥ حركات","x":pick(lambda n:n['cat']=='مد الصلة' and 'كبرى' in n['note'])},
  {"t":"المد العارض للسكون","g":"الفرعي بسبب السكون","f":"حرف مد بعده سكون عارض للوقف: ٢ أو ٤ أو ٦","x":pick(cat('المد العارض للسكون'))},
  {"t":"مد اللين","g":"الفرعي بسبب السكون","f":"واو أو ياء ساكنة بعد فتح، والوقف بعدها: ٢ أو ٤ أو ٦","x":pick(cat('مد اللين'))},
  {"t":"المد اللازم","g":"الفرعي بسبب السكون","f":"حرف مد بعده سكون أصلي أو شدة: ست حركات","x":pick(cat('المد اللازم'))}]},
 {"t":"القلقلة","r":[
  {"t":"القلقلة الصغرى","f":"حرف من «قطب جد» ساكن في وسط الكلمة","x":pick(lambda n:n['cat']=='القلقلة' and qpos(n)=='s')},
  {"t":"القلقلة الوسطى","f":"حرف من «قطب جد» ساكن في آخر الكلمة أو موقوف عليه","x":pick(lambda n:n['cat']=='القلقلة' and qpos(n)=='w')},
  {"t":"القلقلة الكبرى","f":"حرف من «قطب جد» مشدد موقوف عليه","x":pick(cat('القلقلة الكبرى'))}]},
 {"t":"أحكام الميم والنون المشددتين","r":[
  {"t":"الميم المشددة","f":"مّ: غنة حركتين","x":pick(lambda n:n['cat']=='الميم والنون المشددتان' and n['note'].startswith('ميم'))},
  {"t":"النون المشددة","f":"نّ: غنة حركتين","x":pick(lambda n:n['cat']=='الميم والنون المشددتان' and n['note'].startswith('نون'))}]},
 {"t":"همزة الوصل","r":[
  {"t":"إذا كانت مفتوحة مثل (الـ)","f":"تسقط وصلًا، ونبدأ بها مفتوحة","x":pick(lambda n:n['cat']=='همزة الوصل' and wasl(n)=='fat')},
  {"t":"إذا كانت مضمومة","f":"تسقط وصلًا، ونبدأ بها مضمومة","x":pick(lambda n:n['cat']=='همزة الوصل' and wasl(n)=='dam')},
  {"t":"إذا كانت مكسورة","f":"تسقط وصلًا، ونبدأ بها مكسورة","x":pick(lambda n:n['cat']=='همزة الوصل' and wasl(n)=='kas')},
  {"t":"إذا سبقت بحرف واحد","f":"تسقط في النطق مثل (وَٱلنَّهَارِ)","x":pick(lambda n:n['cat']=='همزة الوصل' and wasl(n)=='pre')}]},
 {"t":"إدغام المتماثلين والمتقاربين والمتجانسين","r":[
  {"t":"المتماثلان","f":"حرفان متفقان مخرجًا وصفة","x":pick(cat('إدغام المتماثلين'))},
  {"t":"المتقاربان","f":"حرفان متقاربان مخرجًا أو صفة","x":pick(cat('إدغام المتقاربين'))},
  {"t":"المتجانسان","f":"حرفان متفقان مخرجًا مختلفان صفة","x":pick(cat('إدغام المتجانسين'))}]},
 {"t":"أحكام لام التعريف","r":[
  {"t":"اللام القمرية","f":"الـ + الحروف القمرية: لام مظهرة","x":pick(cat('اللام القمرية'))},
  {"t":"اللام الشمسية","f":"الـ + الحروف الشمسية: لام مدغمة","x":pick(cat('اللام الشمسية'))}]},
 {"t":"أحكام متفرقة","r":[
  {"t":"الصفر المستدير","f":"حرف مكتوب لا يُنطق وصلًا ولا وقفًا","x":pick(cat('صفر مستدير'))},
  {"t":"الصفر المستطيل","f":"ألف تثبت وقفًا وتسقط وصلًا","x":pick(cat('صفر مستطيل'))},
  {"t":"لفظ الجلالة","f":"يُفخَّم، ويُرقَّق بعد كسر","x":pick(cat('لفظ الجلالة'))}]},
]
def cnt(r): return len(r.get('x',[]))+sum(len(s['x']) for s in r.get('s',[]))
for c in T:
    print(c['t'],[ (r['t'],cnt(r)) for r in c['r']])
print('two-word',TWO)
json.dump({"T":T,"N":NOTES},open('/home/claude/app/d/tj.json','w'),ensure_ascii=False,separators=(',',':'))
import os;print(os.path.getsize('/home/claude/app/d/tj.json'))


# ---- whole Quran, every place: own glyph table, words shaped with the mushaf font and colored like the dictionary ----
import sys,time
sys.path.insert(0,'/home/claude/color');sys.path.insert(0,'/home/claude/mujam')
from svgpage import shape,char_kinds,GS
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
KINDS=['jalala','silent','short','long','sakin','tanween','shadda','wasl','qamari','shamsi','marbuta','maftuha','waqf']
gidx={};gl=[];YB=[0,0]
def G(name):
    if name not in gidx: gidx[name]=len(gl);gl.append(name)
    return gidx[name]
def glyphs(g):
    out=[]
    for name,x,y,k,parts,a in g:
        i=G(name);bp=BoundsPen(GS);GS[name].draw(bp)
        if bp.bounds: YB[0]=min(YB[0],bp.bounds[1]+y);YB[1]=max(YB[1],bp.bounds[3]+y)
        if parts: out.append([i,round(x),round(y),[[round(p[0],3),round(p[1],3),KINDS.index(p[2])] for p in parts],round(a)])
        else: out.append([i,round(x),round(y),KINDS.index(k) if k in KINDS else 2])
    return out
SG=[];SGI={}
def sgid(seg):
    seg=seg.strip()
    if seg not in SGI:
        try: g,adv=shape(seg,char_kinds(seg.replace(' ','')) if ' ' not in seg else [k for p in seg.split(' ') for k in (char_kinds(p)+['short'])][:-1]);SGI[seg]=len(SG);SG.append([round(adv),glyphs(g)])
        except Exception as ex: SGI[seg]=-1
    return SGI[seg]
SH={}
def shp(w):
    if w not in SH:
        g,adv=shape(w,char_kinds(w));SH[w]=[round(adv),glyphs(g)]
    return SH[w]
q=json.load(open('/home/claude/q/package/dist/quran.json'))
WS={}
for su in q:
    for v in su['verses']:
        WS[(su['id'],v['id'])]=[x for x in re.sub('[\u06d6-\u06dc\u06de\u06e9]','',v['text']).split()]
TWOC=lambda n:(' ' in n['seg']) or n['cat']=='المد المنفصل' or (n['cat']=='مد الصلة' and 'كبرى' in n['note'])
order=[]
for ci,c in enumerate(T):
    for ri,r in enumerate(c['r']):
        if 'x' in r: order.append((ci,ri,None))
        for si,qq in enumerate(r.get('s',[])): order.append((ci,ri,si))
assert len(order)==len(PRED)
ALL=json.load(open('/tmp/tjq_notes.json'))
for n in ALL: n['word']=n['raw']
GRP={0:'a',1:'b',2:'b',3:'b',4:'c',5:'c',6:'c',7:'c',8:'c'}
OUT={g:{"W":[],"Q":{}} for g in 'abc'};WI={g:{} for g in 'abc'}
def wid(g,w):
    if w not in WI[g]: WI[g][w]=len(OUT[g]['W']);OUT[g]['W'].append(shp(w)+[w])
    return WI[g][w]
t=time.time();tot=0
for (ci,ri,si),f in zip(order,PRED):
    node=T[ci]['r'][ri] if si is None else T[ci]['r'][ri]['s'][si]
    cnt={}
    g=GRP[ci];L=[]
    for n in ALL:
        if not f(n): continue
        cnt[n['s']]=cnt.get(n['s'],0)+1
        if 78<=n['s']<=114: continue
        e=[n['s'],n['a'],n['i'],wid(g,n['raw']),ni(n['note']),-1,sgid(n['seg'])]
        if TWOC(n):
            ws=WS[(n['s'],n['a'])]
            if n['i']<len(ws): e[5]=wid(g,ws[n['i']])
        L.append(e)
    node['n']={str(k):v for k,v in sorted(cnt.items())}
    OUT[g]['Q'][str(ci)+':'+(f"{ri}" if si is None else f"{ri}.{si}")]=L;tot+=len(L)
    print(ci,ri,si,len(L),len(SH),round(time.time()-t),flush=True)
import os
for g,D in OUT.items():
    json.dump(D,open(f'/home/claude/app/d/tjq{g}.json','w'),ensure_ascii=False,separators=(',',':'))
    print(g,len(D['W']),os.path.getsize(f'/home/claude/app/d/tjq{g}.json')//1024,'KB')
# seg ids for the Juz Amma crops, matched by place and note
SEGK={(n['k'],n['note']):n['seg'] for n in N}
def addseg(e):
    k=f"{e[0]}:{e[1]}:{e[2]}";e.append(sgid(SEGK.get((k,NOTES[e[8]]),'')) if (k,NOTES[e[8]]) in SEGK else -1)
for c in T:
    for r in c['r']:
        for e in r.get('x',[]): addseg(e)
        for qq in r.get('s',[]):
            for e in qq['x']: addseg(e)
# every note of every word: "s:a:i" -> [[catIdx,noteIdx],...]
CATS=[];CI={}
WN={}
for n in ALL:
    c=n['cat']
    if c not in CI: CI[c]=len(CATS);CATS.append(c)
    WN.setdefault(str(n['s']),{}).setdefault(f"{n['a']}:{n['i']}",[]).append([CI[c],ni(n['note'])])
P=[]
for nm in gl:
    pen=SVGPathPen(GS);GS[nm].draw(pen);P.append(pen.getCommands())
OUTA=json.load(open("/home/claude/app/d/tjqa.json"));KM={}
for n in ALL:
    if 78<=n['s']<=114:
        k=f"{n['s']}:{n['a']}:{n['i']}"
        if k not in KM:
            m=0
            for kk in char_kinds(n['raw']):
                if kk in KINDS: m|=1<<KINDS.index(kk)
            KM[k]=m
OUTA["C"]=CATS;OUTA["WN"]=WN;OUTA["K"]=KM;json.dump(OUTA,open("/home/claude/app/d/tjqa.json","w"),ensure_ascii=False,separators=(",",":"))
json.dump({"T":T,"N":NOTES,"P":P,"Y":YB,"SG":SG},open('/home/claude/app/d/tj.json','w'),ensure_ascii=False,separators=(',',':'))
print('tj.json',os.path.getsize('/home/claude/app/d/tj.json')//1024,'KB','examples',tot,'glyphs',len(gl))
