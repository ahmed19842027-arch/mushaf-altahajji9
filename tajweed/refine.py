import json,numpy as np
from PIL import Image
D=json.load(open('/home/claude/app/d/tj.json'))
IM={}
def ink(p):
    if p not in IM:
        a=np.asarray(Image.open(f'/home/claude/app/pg/{p}.webp').convert('L')).astype(np.int16)
        IM[p]=(a<200)
    return IM[p]
def snap(m,y0,y1,x,rng=28,side=0):
    band=m[max(0,y0):y1]
    prof=band.sum(0)
    lo=max(0,x-rng);hi=min(m.shape[1]-1,x+rng)
    best=None
    for c in range(lo,hi+1):
        score=prof[c]*10+abs(c-x)
        if best is None or score<best[0]: best=(score,c)
    return best[1]
n=0
def fix(e):
    global n
    s,a,i,p,x,y,w,h,ni=e[:9]
    m=ink(p);y0=int(y+h*0.12);y1=int(y+h*0.88)
    L=snap(m,y0,y1,x);Rr=snap(m,y0,y1,x+w)
    if Rr-L>20: e[4]=L;e[6]=Rr-L;n+=1
    if len(e)>10:
        p2,x2,y2,w2,h2=e[9:14];m2=ink(p2);a0=int(y2+h2*0.12);a1=int(y2+h2*0.88)
        L2=snap(m2,a0,a1,x2);R2=snap(m2,a0,a1,x2+w2)
        if R2-L2>20: e[10]=L2;e[12]=R2-L2
for c in D['T']:
    for r in c['r']:
        for e in r.get('x',[]): fix(e)
        for q in r.get('s',[]):
            for e in q['x']: fix(e)
json.dump(D,open('/home/claude/app/d/tj.json','w'),ensure_ascii=False,separators=(',',':'))
print('refined',n)
