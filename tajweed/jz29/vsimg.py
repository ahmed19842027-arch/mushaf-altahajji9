# مقارنة ألوان المحرك بألوان صفحات المؤلف (جزء عمّ) كلمةً كلمة
import json,sys,re,collections
import numpy as np
from PIL import Image
sys.path.insert(0,'/home/claude/color');sys.path.insert(0,'/home/claude/tajweed')
from colorize import word_units,COL
from engine import units
q=json.load(open('/home/claude/q/package/dist/quran.json'))
V={(s['id'],v['id']):v['text'] for s in q for v in s['verses']}
B=json.load(open('/home/claude/handoff/mushaf-altahajji/color/data/page_word_boxes.json'))
NAMES=list(COL);PAL=np.array([[int(COL[k][i:i+2],16) for i in (1,3,5)] for k in NAMES],float)
def kinds_img(img,b):
    x0,y0,w,h=int(b['x']),int(b['y']),int(b['w_']),int(b['h'])
    a=np.asarray(img.crop((x0+2,y0+4,x0+w-2,y0+h-4)).convert('RGB'),float).reshape(-1,3)
    sat=a.max(1)-a.min(1);lum=a.mean(1)
    a=a[(lum<200)]  # ink only
    if len(a)<30:return None
    d=((a[:,None,:]-PAL[None])**2).sum(2);i=d.argmin(1);ok=d.min(1)<55**2
    c=collections.Counter(np.array(NAMES)[i[ok]]);n=sum(c.values())
    return {k:v/n for k,v in c.items() if v/n>0.04 and v>25}
WU={}
def eng(k):
    s,a,i=map(int,k.split(':'))
    ws=units(V[(s,a)],0,0)
    if i-1>=len(ws):return None,None
    w=ws[i-1];us=word_units(w)
    ks=set('maftuha' if x=='maftuha+tanween' else x for x,_ in us)
    if any(x=='maftuha+tanween' for x,_ in us):ks.add('tanween')
    return ks,''.join(u.l+''.join(u.m) for u in w)
res=[];
for p,L in B.items():
    img=Image.open(f'/home/claude/app/pg/{int(p)-580}.webp')
    for b in L:
        if b['k'].count(':')!=2:continue
        ki=kinds_img(img,b)
        if ki is None:continue
        ke,t=eng(b['k'])
        if ke is None:continue
        res.append((b['k'],t,ke,ki))
agree=0;dis=collections.Counter();ex=collections.defaultdict(list)
for k,t,ke,ki in res:
    si=set(ki)
    # qamari black vs outline noise: ignore qamari/silent tiny shares
    if si==ke:agree+=1;continue
    miss=ke-si;extra=si-ke
    key=('-'+','.join(sorted(miss)) if miss else '')+(' +'+','.join(sorted(extra)) if extra else '')
    dis[key]+=1;ex[key].append(f'{k} {t}')
print('words',len(res),'exact match',agree)
for key,n in dis.most_common(40):print(n,key,' | ',' ; '.join(ex[key][:4]))
json.dump([(k,t,sorted(ke),ki) for k,t,ke,ki in res],open('/home/claude/jz29/vsimg.json','w'),ensure_ascii=False)
