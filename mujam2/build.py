import json,os,re
q=json.load(open('/home/claude/q/package/dist/quran.json'))
I=json.load(open('d/index.json'))['I']
b=open('/home/claude/mujam/build.py').read()
DESC=json.loads(b.split('DESC=')[1].split('\n')[0])
G=eval(re.search(r'GROUPS=(\[.*?\])\nCOL',b,re.S).group(1))
COL=dict(jalala='#044f28',silent='#939598',short='#21409a',long='#00a651',sakin='#ed1c24',tanween='#00aeef',shadda='#6a3c00',wasl='#f7941d',qamari='#231f20',shamsi='#d5b700',marbuta='#92278f',maftuha='#c77eb5',waqf='#231f20')
KINDS=['jalala','silent','short','long','sakin','tanween','shadda','wasl','qamari','shamsi','marbuta','maftuha','waqf']
css=''.join(f'.k{i}{{fill:{COL[k]}}}' for i,k in enumerate(KINDS))
WA=json.load(open('/home/claude/husary/wa.json'))
AV=sorted(f[:-4] for f in os.listdir('/home/claude/tan/out/a'))
data=dict(WA=WA,G=G,O=[s['name'] for s in q],SID={s['name']:s['id'] for s in q},DS=DESC,AV=AV,F={c:f for c,_,_,f in I},N={c:n for c,n,_,_ in I},M={c:m for c,_,m,_ in I},NM=json.load(open('/home/claude/mujam/nm.json')))
# words index for lookup from the mushaf
WI={}
for ci,(c,_,_,f) in enumerate(I):
    for e in json.load(open(f))['E']:
        WI.setdefault(e[0],[]).append(c)
        if ' ' in e[0]:
            for p in e[0].split(' '):
                if c not in WI.setdefault(p,[]): WI[p].append(c)
json.dump(WI,open('d/words.json','w'),ensure_ascii=False,separators=(',',':'))
html=open('tpl.html').read().replace('/*CSS*/',css).replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':')))
open('index.html','w').write(html);print(len(html))
