import json,sys
sys.path.insert(0,'/home/claude/color')
from svgpage import build, COL
q=json.load(open('/home/claude/q/package/dist/quran.json'))
def tokens(s,a,b,basm=True):
    t=[]
    if basm: t.append(('center',q[0]['verses'][0]['text'],True))
    for v in q[s-1]['verses'][a-1:b]:
        for w in v['text'].split(): t.append(('w',w))
        t.append(('ay',v['id']))
    return t
def svg(tok,width=1000,size=46):
    pad=size*0.6
    body,h=build(tok,width-2*pad,size,size*2.05)
    body=f'<g transform="translate({pad:.1f},0)">{body}</g>'
    css=''.join(f'.k-{k}{{fill:{c}}}' for k,c in COL.items())
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {h:.0f}" width="100%"><style>{css}</style>{body}</svg>'
if __name__=='__main__':
    open('t.svg','w').write(svg(tokens(101,1,11)))
    open('t.html','w').write('<html><body style="margin:0;width:1000px">'+open('t.svg').read()+'</body></html>')
