import json,sys
sys.path.insert(0,'/home/claude/tajweed')
import engine,pages
B=json.load(open('/home/claude/handoff/mushaf-altahajji/color/data/page_word_boxes.json'))
G={}
for pg,L in B.items():
    for b in L: G[b['k']]=(int(pg)-580,b)
notes=[];miss=0;seen=set()
for p in range(17,40):
    ns,wtext,meta=engine.page_items(pages.verses(p))
    idx=[];prev=None;c=0
    for (s,a,last) in meta:
        if (s,a)!=prev: c=0;prev=(s,a)
        c+=1;idx.append(c)
    for n in ns:
        k=f"{n['sura']}:{n['ayah']}:{idx[n['wi']]}"
        if k not in G: miss+=1;continue
        key=(k,n['cat'],n['note'])
        if key in seen: continue
        seen.add(key)
        notes.append(dict(k=k,cat=n['cat'],note=n['note'],word=n['word'],seg=n['seg']))
print(len(notes),miss)
json.dump(notes,open('/tmp/tj_notes.json','w'),ensure_ascii=False)
