import json,sys
sys.path.insert(0,'/home/claude/color');sys.path.insert(0,'/home/claude/mujam')
from svgpage import shape,char_kinds,GS
def ck(w):
    out=[]
    for i,p in enumerate(w.split(' ')):
        if i: out.append('short')
        out+=char_kinds(p)
    return out
from boxes import segs_of,fname,isbase
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
T=json.load(open('/home/claude/q/tables_all.json'))
KINDS=['jalala','silent','short','long','sakin','tanween','shadda','wasl','qamari','shamsi','marbuta','maftuha','waqf']
NJ=set('اٱأإآدذرزوؤءةى')
gidx={};gl=[];ymin=ymax=0
def G(name):
    global ymin,ymax
    if name not in gidx: gidx[name]=len(gl);gl.append(name)
    return gidx[name]
def glyphs(g):
    global ymin,ymax
    out=[]
    for name,x,y,k,parts,a in g:
        i=G(name)
        bp=BoundsPen(GS);GS[name].draw(bp)
        if bp.bounds: ymin=min(ymin,bp.bounds[1]+y);ymax=max(ymax,bp.bounds[3]+y)
        if parts: out.append([i,x,y,[[round(p[0],3),round(p[1],3),KINDS.index(p[2])] for p in parts],a])
        else: out.append([i,x,y,KINDS.index(k) if k in KINDS else 2])
    return out
def bases(w,ix): return [w[j] for j in ix if isbase(w[j])]
cache={}
def word(w):
    if w in cache: return cache[w]
    if ' ' in w:
        g,adv=shape(w,ck(w));cache[w]=[adv,glyphs(g),[b for p in w.split(' ') for b in word(p)[2]]];return cache[w]
    g,adv=shape(w,char_kinds(w));ks=char_kinds(w);S=segs_of(w);bx=[]
    for n,(k,ix,seg,_) in enumerate(S):
        txt=''.join(w[j] for j in ix);kk=[ks[j] for j in ix]
        pb=bases(w,S[n-1][1]) if n else [];nb=bases(w,S[n+1][1]) if n+1<len(S) else [];mb=bases(w,ix)
        if pb and pb[-1] not in NJ and mb and mb[0]!='ء': txt='\u200d'+txt;kk=[kk[0]]+kk
        if nb and mb and mb[-1] not in NJ and nb[0]!='ء': txt=txt+'\u200d';kk=kk+[kk[-1]]
        g2,a2=shape(txt,kk);bx.append([a2,glyphs(g2),fname(k,seg)])
    cache[w]=[adv,glyphs(g),bx];return cache[w]
idx=[]
for ci,(cat,ws) in enumerate(T.items()):
    E=[[e['w'],e['n'],e['c'],e['loc'],e.get('mp',0),e.get('tg',0),e.get('tm',0),e.get('lv',0),e.get('lc',0),e.get('sp',0),e.get('sa',0),e.get('pt',''),e.get('kl',''),e.get('tl',0),e.get('ak',''),e.get('sg',''),e.get('sl',''),e.get('so',''),e.get('ms',0)] for e in ws]
    Wd={e['w']:word(e['w']) for e in ws}
    json.dump(dict(E=E,W=Wd),open(f'd/c{ci}.json','w'),ensure_ascii=False,separators=(',',':'))
    idx.append([cat,len(ws),sum(e['c'] for e in ws),f'd/c{ci}.json'])
    print(ci,cat,len(ws),flush=True)
P=[]
for n in gl:
    pen=SVGPathPen(GS);GS[n].draw(pen);P.append(pen.getCommands())
json.dump(dict(I=idx,P=P,Y=[ymin,ymax]),open('d/index.json','w'),ensure_ascii=False,separators=(',',':'))
print('glyphs',len(gl))
