# مقارنة تلوين جزء تبارك بأنماط جزء عمّ والفاتحة والملك (المعتمدة من المؤلف)
import sys,json,re,collections
sys.path.insert(0,'/home/claude/color');sys.path.insert(0,'/home/claude/tajweed')
from colorize import word_units
from engine import units
q=json.load(open('/home/claude/q/package/dist/quran.json'))
SN={s['id']:s['name'] for s in q}
SPECIAL='اويىٱةتلهآءأإؤئ'
def lc(l): return l if l in SPECIAL else 'C'
def sig(kind,seg,last):
    return kind+'|'+' '.join(lc(u.l)+''.join(sorted(u.m)) for u in seg)+('|END' if last else '')
def words(sid):
    for v in next(s for s in q if s['id']==sid)['verses']:
        for i,w in enumerate(units(v['text'],0,0)):
            yield v['id'],i+1,w
def wtxt(w): return ''.join(u.l+''.join(u.m) for u in w)
base=collections.Counter();bex={}
for sid in [1,67]+list(range(78,115)):
    for a,i,w in words(sid):
        us=word_units(w)
        for k,(kind,seg) in enumerate(us):
            s=sig(kind,seg,k==len(us)-1);base[s]+=1;bex.setdefault(s,(sid,a,wtxt(w)))
new=collections.defaultdict(list);tot=0;wn=0;stats=collections.Counter()
for sid in range(68,78):
    for a,i,w in words(sid):
        tot+=1;us=word_units(w);flag=False
        for k,(kind,seg) in enumerate(us):
            stats[kind]+=1
            s=sig(kind,seg,k==len(us)-1)
            if s not in base:new[s].append((sid,a,i,wtxt(w),''.join(u.l+''.join(u.m) for u in seg)));flag=True
        wn+=flag
print('words',tot,'words with unseen pattern',wn,'unseen patterns',len(new))
print(dict(stats))
for s,L in sorted(new.items(),key=lambda x:-len(x[1])):
    print(len(L),s,' | ',' ; '.join(f'{SN[x[0]]} {x[1]}: {x[3]} [{x[4]}]' for x in L[:3]))
