import json,sys,re,time
sys.path.insert(0,'/home/claude/tajweed')
import engine
q=json.load(open('/home/claude/q/package/dist/quran.json'))
W=json.load(open('/tmp/allW.json'))
def norm(s): 
    s=re.sub('[\u0640\u06d6-\u06dc\u06de\u06e9]','',s)
    return s.replace('\u0652','\u06e1').replace('\u0657','\u064b').replace('\u065e','\u064c').replace('\u0656','\u064d').replace('\u06e2','')
WN={norm(k):k for k in W}
notes=[];miss=0;t=time.time()
for su in q:
    s=su['id']
    vs=[(s,v['id'],v['text']) for v in su['verses']]
    ns,wtext,meta=engine.page_items(vs)
    idx=[];prev=None;c=0
    for (ss,a,last) in meta:
        if (ss,a)!=prev: c=0;prev=(ss,a)
        c+=1;idx.append(c)
    for n in ns:
        wi=n['wi'];w=wtext[wi]
        key=w if w in W else WN.get(norm(w))
        w2=None
        if wi+1<len(wtext) and meta[wi+1][:2]==meta[wi][:2]:
            w2t=wtext[wi+1];w2=w2t if w2t in W else WN.get(norm(w2t))
        if not key: miss+=1
        notes.append(dict(s=s,a=n['ayah'],i=idx[wi],cat=n['cat'],note=n['note'],seg=n['seg'],w=key,w2=w2,raw=w))
print(len(notes),miss,round(time.time()-t))
json.dump(notes,open('/tmp/tjq_notes.json','w'),ensure_ascii=False)
