import json,sys
sys.path.insert(0,'.')
from colorize import color_html
q=json.load(open('/home/claude/q/package/dist/quran.json'))
AR='٠١٢٣٤٥٦٧٨٩'
def ar(n): return ''.join(AR[int(d)] for d in str(n))
def page(spec,title,out,width=900):
    body=[]
    for s,a,b,basm in spec:
        if basm: body.append(f'<div class="bas">{color_html(q[0]["verses"][0]["text"])}</div>')
        body.append('<div class="t">'+' '.join(color_html(v['text'])+f' <span class="ay">{ar(v["id"])}</span>' for v in q[s-1]['verses'][a-1:b])+'</div>')
    h=f'''<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@font-face{{font-family:H;src:url(package/arabic.otf)}}
body{{margin:0;background:#fff}} .pg{{width:{width}px;margin:20px auto;font-family:H;font-size:40px;line-height:2.1;text-align:justify;text-align-last:center}}
.bas{{text-align:center}} .pg span{{font-feature-settings:"liga" 0,"calt" 0}} .ay{{display:inline-block;font:700 15px/34px sans-serif;width:34px;height:34px;border:2px solid #231f20;border-radius:50%;text-align:center;vertical-align:middle;color:#231f20;margin:0 4px}} h1{{font:700 28px sans-serif;text-align:center;color:#21409a}}
</style></head><body><div class="pg"><h1>{title}</h1>{''.join(body)}</div></body></html>'''
    open(out,'w').write(h)
if __name__=='__main__':
    page([(78,1,11,True)],'سورة النبأ — تلوين آلي','naba.html')
