import json,sys
sys.path.insert(0,'/home/claude/color')
from svgpage import shape,char_kinds,GS
def ck(w):
    out=[]
    for i,p in enumerate(w.split(' ')):
        if i: out.append('short')
        out+=char_kinds(p)
    return out
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
T=json.load(open('/home/claude/q/tables.json'))
KINDS=['jalala','silent','short','long','sakin','tanween','shadda','wasl','qamari','shamsi','marbuta','maftuha','waqf']
gidx={};gl=[];W={};ymin=ymax=0
for cat,ws in T.items():
    for e in ws:
        w=e['w']
        if w in W: continue
        g,adv=shape(w,ck(w));out=[]
        for name,x,y,k,parts,a in g:
            if name not in gidx:
                gidx[name]=len(gl);gl.append(name);bp=BoundsPen(GS);GS[name].draw(bp)
                if bp.bounds: ymin=min(ymin,bp.bounds[1]+y);ymax=max(ymax,bp.bounds[3]+y)
            if parts: out.append([gidx[name],x,y,[[round(p[0],3),round(p[1],3),KINDS.index(p[2])] for p in parts],a])
            else: out.append([gidx[name],x,y,KINDS.index(k) if k in KINDS else 2])
        W[w]=[adv,out]
P=[]
for n in gl:
    pen=SVGPathPen(GS);GS[n].draw(pen);P.append(pen.getCommands())
json.dump(dict(T=T,W=W,P=P,Y=[ymin,ymax]),open('data.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(W),len(gl))

# ---- spelling boxes for every word
from boxes import segs_of, fname, isbase
NJ=set('اٱأإآدذرزوؤءةى')
def bases(w,ix): return [w[j] for j in ix if isbase(w[j])]
B={}
def boxes1(w):
    ks=char_kinds(w); S=segs_of(w); out=[]
    for n,(k,ix,seg,_) in enumerate(S):
        txt=''.join(w[j] for j in ix); kk=[ks[j] for j in ix]
        pb=bases(w,S[n-1][1]) if n else []; nb=bases(w,S[n+1][1]) if n+1<len(S) else []
        mb=bases(w,ix)
        if pb and pb[-1] not in NJ and mb and mb[0]!='ء': txt='\u200d'+txt; kk=[kk[0]]+kk
        if nb and mb and mb[-1] not in NJ and nb[0]!='ء': txt=txt+'\u200d'; kk=kk+[kk[-1]]
        g,adv=shape(txt,kk); gg=[]
        for name,x,y,kd,parts,a in g:
            if name not in gidx:
                gidx[name]=len(gl);gl.append(name)
            gg.append([gidx[name],x,y,KINDS.index(kd) if kd in KINDS else 2])
        out.append([adv,gg,fname(k,seg)])
    return out
for w in W: B[w]=[b for p in w.split(' ') for b in boxes1(p)]
P=[]
for n in gl:
    pen=SVGPathPen(GS);GS[n].draw(pen);P.append(pen.getCommands())
json.dump(dict(T=T,W=W,B=B,P=P,Y=[ymin,ymax]),open('data.json','w'),ensure_ascii=False,separators=(',',':'))
print('boxes',len(B))
