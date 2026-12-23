import json,re,sys,os,difflib
sys.path.insert(0,'/home/claude/color');sys.path.insert(0,'/home/claude/mujam')
from svgpage import shape,char_kinds,GS
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
KINDS=['jalala','silent','short','long','sakin','tanween','shadda','wasl','qamari','shamsi','marbuta','maftuha','waqf']
class GT:
    def __init__(s,off=0): s.gidx={};s.gl=[];s.Y=[0,0];s.off=off;s.SH={}
    def G(s,n):
        if n not in s.gidx: s.gidx[n]=len(s.gl);s.gl.append(n)
        return s.gidx[n]+s.off
    def glyphs(s,g):
        out=[]
        for name,x,y,k,parts,a in g:
            i=s.G(name);bp=BoundsPen(GS);GS[name].draw(bp)
            if bp.bounds: s.Y[0]=min(s.Y[0],bp.bounds[1]+y);s.Y[1]=max(s.Y[1],bp.bounds[3]+y)
            if parts: out.append([i,round(x),round(y),[[round(p[0],3),round(p[1],3),KINDS.index(p[2])] for p in parts],round(a)])
            else: out.append([i,round(x),round(y),KINDS.index(k) if k in KINDS else 2])
        return out
    def shp(s,w):
        if w not in s.SH:
            g,adv=shape(w,char_kinds(re.sub('[\u06dc]','',w)) if False else char_kinds(w));s.SH[w]=[round(adv),s.glyphs(g)]
        return s.SH[w]
    def paths(s):
        P=[]
        for nm in s.gl:
            pen=SVGPathPen(GS);GS[nm].draw(pen);P.append(pen.getCommands())
        return P
