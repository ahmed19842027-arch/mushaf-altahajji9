import sys
sys.path.insert(0,'/home/claude/color'); sys.path.insert(0,'/home/claude/tajweed')
from colorize import word_units, TANS
from engine import units, isbase, WAQF, FAT, KAS, DAM, DAG, SW, SY
NM={'ء':'hamza','أ':'hamza','إ':'hamza','ؤ':'hamza','ئ':'hamza','ب':'ba','ت':'ta','ة':'ta','ث':'tha','ج':'jeem','ح':'haa','خ':'khaa','د':'dal','ذ':'thal','ر':'ra','ز':'zay','س':'seen','ش':'sheen','ص':'sad','ض':'dad','ط':'tah','ظ':'thah','ع':'ain','غ':'ghain','ف':'fa','ق':'qaf','ك':'kaf','ل':'lam','م':'meem','ن':'noon','ه':'heh','و':'waw','ي':'ya','ى':'ya'}
VN={FAT:'fatha',KAS:'kasra',DAM:'damma'}
TN={'\u064b':'fath','\u0657':'fath','\u064c':'damm','\u065e':'damm','\u064d':'kasr','\u0656':'kasr'}
def vow(u):
    for v in (FAT,KAS,DAM):
        if v in u.m: return v
def tan(u):
    for c in u.m:
        if c in TN: return TN[c]
def segs_of(w):
    """list of (kind, [char indices], [units]) over the original word string"""
    us=units(w,0,0)[0]; S=word_units(us); uid={}
    for si,(k,seg) in enumerate(S):
        for u in seg: uid[id(u)]=si
    sid=[];ui=-1;cur=None;ch=list(w)
    for j,c in enumerate(ch):
        if isbase(c) or (c=='\u0640' and '\u0654' in ch[j+1:j+3]):
            ui+=1;cur=us[ui] if ui<len(us) else cur
        sid.append(uid.get(id(cur),0) if cur is not None else 0)
    out=[[k,[j for j in range(len(ch)) if sid[j]==si],seg] for si,(k,seg) in enumerate(S)]
    # merge ٱ + lam + next syllable into one box (as recorded: ٱلتَّ / ٱلۡبَ)
    m=[];i=0
    while i<len(out):
        k=out[i][0]
        if k=='wasl' and i+2<len(out) and out[i+1][0] in ('shamsi','qamari'):
            a,b,c=out[i],out[i+1],out[i+2]
            m.append([b[0]+'+',a[1]+b[1]+c[1],a[2]+b[2]+c[2],c[0]]);i+=3;continue
        # «فَٱرۡ»: prefix + wasl + sakin letter are one box of one closed syllable
        if k=='sakin' and i+2<len(out) and out[i+1][0]=='wasl' and out[i+2][0]=='sakin' and len(out[i][2])==1:
            a,b,c=out[i],out[i+1],out[i+2]
            if len(c[2])==1:
                m.append(['sakin',a[1]+b[1]+c[1],a[2]+b[2]+c[2],None]);i+=3;continue
        m.append(out[i]+[None]);i+=1
    return m
def fname(k,seg,inner=None):
    u=seg[0]
    if k in ('shamsi+','qamari+'):
        c=seg[2] if len(seg)>2 else None
        if c is None or len(seg)!=3 or not vow(c) or DAG in c.m: return ''
        return f"lam_{'shamsiya' if k=='shamsi+' else 'qamariya'}_{VN[vow(c)]}_{NM.get(c.l,'')}"
    if k=='short' and len(seg)==1 and vow(u): return f"short_{VN[vow(u)]}_{NM.get(u.l,'')}"
    if k=='marbuta':
        if tan(u): return f"tanween_{tan(u)}_ta"
        if vow(u): return f"short_{VN[vow(u)]}_ta"
    if k=='maftuha' and len(seg)==1 and vow(u): return f"short_{VN[vow(u)]}_ta"
    if k=='tanween' and tan(u): return f"tanween_{tan(u)}_{NM.get(u.l,'')}"
    if k=='long':
        if DAG in u.m: t='alif'
        elif SW in u.m: t='waw'
        elif SY in u.m: t='ya'
        elif len(seg)>1: t={'ا':'alif','ى':'alif','آ':'alif','و':'waw','ي':'ya'}.get(seg[1].l,'')
        else: t=''
        return f"madd_{t}_{NM.get(u.l,'')}" if t else ''
    return ''
