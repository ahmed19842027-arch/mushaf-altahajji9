import json,re,sys
sys.path.insert(0,'/home/claude/rasm')
from gt import GT
SK=lambda w:re.sub('[\u064b-\u065f\u0670\u06d6-\u06ed\u0640]','',w)
TJ=json.load(open('/tmp/tj.bak58.json')); C=json.load(open('/tmp/tjqc.bak58.json'))
q=json.load(open('/home/claude/q/package/dist/quran.json'))
RAW={(s['id'],v['id']):[w for w in re.sub('[\u06d6-\u06db\u06de\u06e9]','',v['text']).split() if re.search('[\u0621-\u064a\u0671]',w)] for s in q for v in s['verses']}
CL={k:[re.sub('\u06dc','',w) for w in v] for k,v in RAW.items()}
G=GT(off=len(TJ['P']))
def wid(w):
    W=C['W']
    if not hasattr(wid,'I'): wid.I={x[2]:i for i,x in enumerate(W)}
    if w not in wid.I: wid.I[w]=len(W);W.append(G.shp(w)+[w])
    return wid.I[w]
N=TJ['N']
def ni(t):
    if t not in N: N.append(t)
    return N.index(t)
def ent(s,a,i,note,two=False,raw=False):
    ws=RAW[(s,a)] if raw else CL[(s,a)]
    return [s,a,i,wid(ws[i-1]),ni(note),wid(ws[i]) if two else -1,-1]
def find(s,a,pat,raw=True):
    for i,w in enumerate(RAW[(s,a)]):
        if re.search(pat,w) or re.search(pat,SK(w)): return i+1
    raise Exception((s,a,pat))
subs1=[]
def sub(t,L):
    n={};[n.__setitem__(str(e[0]),n.get(str(e[0]),0)+1) for e in L];return {"t":t,"x":[],"n":n},L
im=[ent(11,41,find(11,41,'مجر'),'تُمال الفتحة نحو الكسرة والألف نحو الياء، وهو موضع الإمالة الوحيد لحفص',raw=True)]
ish=[ent(12,11,find(12,11,'تأمنا'),'تُدغم النون الأولى في الثانية مع ضم الشفتين إشارةً إلى الضمة',raw=True)]
tas=[ent(41,44,find(41,44,'ءاعجمي'),'تُسهَّل الهمزة الثانية بين الهمزة والألف',raw=True)]
sk=[]
for s,a,pat,two,note in [(18,1,'عوجا',False,'سكتة لطيفة بلا تنفس على الألف ثم يُوصل بما بعده'),(36,52,'مرقدنا',False,'سكتة لطيفة بلا تنفس على الألف ثم يُبدأ بما بعده'),(75,27,'^مَنۡ',True,'سكتة لطيفة على النون تمنع إدغامها في الراء'),(83,14,'^كَلَّاۖ?$|^بَلۡ',True,'سكتة لطيفة على اللام تمنع إدغامها في الراء'),(69,28,'ماليه',True,'سكتة لطيفة على الهاء، ويجوز لحفص إدغامها في الهاء بعدها')]:
    i=find(s,a,pat);w=RAW[(s,a)][i-1]
    if s==83: i=[k+1 for k,x in enumerate(RAW[(s,a)]) if x.startswith('بَلۡ')][0]
    sk.append(ent(s,a,i,note,two=two and i<len(RAW[(s,a)]),raw=True))
# التقاء الساكنين
TN=re.compile('[\u064b-\u064d\u0657\u065e\u0656]')
tn=[];md=[]
for (s,a),ws in CL.items():
    for i in range(len(ws)-1):
        w,nx=ws[i],ws[i+1]
        if not nx.startswith('ٱ'): continue
        m=re.search('([\u0621-\u064a])([^\u0621-\u064a]*)$',w); L,M=m.group(1),m.group(2)
        if TN.search(w[-4:]) and (TN.search(M) or (L in 'اى' and TN.search(w[-4:-1]))):
            tn.append(ent(s,a,i+1,'نون التنوين ساكنة وأول ما بعدها ساكن، فتُكسر وصلًا للتخلص من التقاء الساكنين',two=True));continue
        if TN.search(M): continue
        long_=(L in 'ى' and not re.search('[\u064e-\u0650]',M)) or (L=='ا' and not re.search('[\u064e-\u0650\u0652]',M)) or (L=='ا' and '\u0652' in M and re.search('و[^\u0621-\u064a]*ا\u0652$',w)) or (L in 'وي' and M=='')
        if long_: md.append(ent(s,a,i+1,'حرف المد آخر الكلمة وأول ما بعدها ساكن، فيسقط المد من النطق وصلًا ويثبت وقفًا',two=True))
S1=[sub("الإمالة",im),sub("الإشمام",ish),sub("التسهيل",tas),sub("السكت",sk)]
S2=[sub("التنوين قبل همزة الوصل",tn),sub("حرف المد قبل همزة الوصل",md)]
old=TJ['T'][8]; jal=old['r'][2]
TJ['T'][8]={"t":"مواضع خاصة في رواية حفص","r":[
 {"t":"أداء خاص","f":"إمالة، وإشمام، وتسهيل، وسكت في مواضع محددة","s":[x[0] for x in S1]},
 {"t":"التقاء الساكنين","f":"ساكنان متواليان وصلًا: يُكسر التنوين، ويسقط حرف المد","s":[x[0] for x in S2]},
 jal]}
Q=C['Q']; Q.pop('8:0',None); Q.pop('8:1',None)
for j,(_,L) in enumerate(S1): Q[f'8:0.{j}']=L
for j,(_,L) in enumerate(S2): Q[f'8:1.{j}']=L
TJ['P']+=G.paths(); TJ['Y']=[min(TJ['Y'][0],G.Y[0]),max(TJ['Y'][1],G.Y[1])]
json.dump(TJ,open('/home/claude/app/d/tj.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(C,open('/home/claude/app/d/tjqc.json','w'),ensure_ascii=False,separators=(',',':'))
print('tn',len(tn),'md',len(md),'newglyphs',len(G.gl),[e[:3] for e in sk])
