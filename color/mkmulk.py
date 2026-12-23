import json,sys
sys.path.insert(0,'/home/claude/color')
import svgpage
from svgpage import build, COL, shape, gpath, defs, UPEM
q=json.load(open('/home/claude/q/package/dist/quran.json'))
W=1000;SIZE=46;pad=SIZE*0.6
tok=[('center',q[0]['verses'][0]['text'],True)]
for v in q[66]['verses'][0:12]:
    for w in v['text'].split(): tok.append(('w',w))
    tok.append(('ay',v['id']))
body,h=build(tok,W-2*pad,SIZE,SIZE*2.05)
# sura title in the same font, black
g,adv=shape('سُورَةُ ٱلۡمُلۡكِ');s=SIZE*1.05/UPEM;tw=adv*s
title=''.join(f'<use href="#{gpath(n)}" transform="translate({(W-tw)/2+x*s:.1f},{SIZE*1.25-y*s:.1f}) scale({s:.4f},{-s:.4f})" fill="#231f20"/>' for n,x,y,k,_p,_a in g)
TH=SIZE*1.9
frame=f'<rect x="{W*0.22:.0f}" y="4" width="{W*0.56:.0f}" height="{TH-8:.0f}" rx="12" fill="none" stroke="#231f20" stroke-width="4"/><rect x="{W*0.22+7:.0f}" y="11" width="{W*0.56-14:.0f}" height="{TH-22:.0f}" rx="8" fill="none" stroke="#231f20" stroke-width="1.5"/>'
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {TH+h:.0f}" width="100%" role="img" aria-label="سورة الملك، الآيات ١ إلى ١٢، ملونة بألوان مصحف التهجي">{defs()}{frame}{title}<g transform="translate({pad:.1f},{TH:.1f})">{body}</g></svg>'
NAMES=[('jalala','لفظ الجلالة'),('silent','حروف تكتب ولا تنطق'),('short','الأصوات القصيرة'),('long','الأصوات الطويلة'),('sakin','المقطع الساكن'),('tanween','التنوين'),('shadda','الشدة'),('wasl','همزة الوصل'),('qamari','اللام القمرية'),('shamsi','اللام الشمسية'),('marbuta','التاء المربوطة'),('maftuha','التاء المفتوحة')]
css=''.join(f'.k-{k}{{fill:{COL[k]}}}body.h-{k} .k-{k}{{fill:transparent}}body.f.h-{k} .k-{k}{{fill:#d9d9d9}}' for k,_ in NAMES)
chips=''.join(f'<button class="chip" data-k="{k}" aria-pressed="true"><i style="background:{COL[k]}"></i>{n}</button>' for k,n in NAMES)
html=f'''<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>مصحف التهجي — سورة الملك (تلوين آلي)</title>
<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;700;800&display=swap" rel="stylesheet">
<style>
:root{{--navy:#21409a;--gold:#c9a227}}*{{box-sizing:border-box}}
body{{margin:0;background:#eef0f7;color:#1a1d33;font:16px/1.6 Tajawal,system-ui,sans-serif}}
header{{background:var(--navy);color:#fff;padding:16px}}header div{{max-width:900px;margin:auto}}
header h1{{margin:0;font-size:clamp(24px,5vw,34px);font-weight:800;line-height:1.2}}header p{{margin:6px 0 0;opacity:.85;font-size:15px}}
main{{max-width:900px;margin:auto;padding:14px}}
.page{{background:#fff;border-radius:16px;padding:16px clamp(6px,2vw,20px) 20px;border:6px double var(--navy);box-shadow:0 0 0 3px var(--gold) inset}}
.page svg{{display:block}}
{css}
.legend{{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:14px}}
.chip{{display:flex;align-items:center;gap:7px;min-height:44px;padding:6px 12px;border-radius:999px;border:2px solid #dfe2ee;background:#fff;color:#231f20;font:700 14px Tajawal,sans-serif;cursor:pointer}}
.chip i{{width:16px;height:16px;border-radius:50%}}.chip[aria-pressed=false]{{opacity:.38}}
.tools{{display:flex;gap:8px;justify-content:center;margin-top:10px;flex-wrap:wrap}}
.btn{{min-height:44px;padding:8px 16px;border-radius:12px;border:0;background:#e7eaf6;color:var(--navy);font:700 15px Tajawal,sans-serif;cursor:pointer}}
body.mono [class^="k-"]{{fill:#231f20!important}}body.mono .legend,body.mono .tools:not(:last-of-type){{display:none}}.btn.mode{{background:var(--navy);color:#fff}}
.note{{font-size:14px;color:#5a5f7a;margin:14px 4px 0}}button:focus-visible{{outline:3px solid var(--gold);outline-offset:2px}}
</style></head><body>
<header><div><h1>مصحف التهجي · سورة الملك</h1><p>أول صفحة من سورة الملك، ملوّنة آليًا بألوان الظواهر الصوتية الاثنتي عشرة.</p></div></header>
<main><section class="page">{svg}
<div class="legend" id="legend">{chips}</div>
<div class="tools"><button class="btn" id="all">إظهار كل الألوان</button><button class="btn" id="none">إخفاء كل الألوان</button><button class="btn" id="faint" aria-pressed="false">إظهار المخفي خفيفًا</button></div>
<div class="tools"><button class="btn mode" id="mono" aria-pressed="false">النص بدون ألوان</button></div>
</section>
<p class="note">النص مرسوم بخط مجمع الملك فهد العثماني (رواية حفص) كما يرسمه الخط نفسه، حرفًا وعلامةً، ثم لُوّن كل حرف وكل علامة بلون ظاهرتها حسب قواعد مصحف التهجي. يحتاج مراجعة المراجع قبل اعتماده. توزيع الأسطر ليس مطابقًا لصفحة المصحف.</p>
</main>
<script>
const K=[...document.querySelectorAll('.chip')].map(b=>b.dataset.k),on=new Set(K),B=document.body;
function apply(){{K.forEach(k=>B.classList.toggle('h-'+k,!on.has(k)));document.querySelectorAll('.chip').forEach(b=>b.setAttribute('aria-pressed',on.has(b.dataset.k)))}}
document.getElementById('legend').onclick=e=>{{const b=e.target.closest('.chip');if(!b)return;const k=b.dataset.k;
 if(on.size===K.length){{on.clear();on.add(k)}}else if(on.has(k)){{on.delete(k);if(!on.size)K.forEach(x=>on.add(x))}}else on.add(k);apply()}};
document.getElementById('all').onclick=()=>{{K.forEach(x=>on.add(x));apply()}};
document.getElementById('none').onclick=()=>{{on.clear();apply()}};
document.getElementById('faint').onclick=e=>{{B.classList.toggle('f');const f=B.classList.contains('f');e.currentTarget.setAttribute('aria-pressed',f);e.currentTarget.textContent=f?'إخفاء المخفي تمامًا':'إظهار المخفي خفيفًا'}};
document.getElementById('mono').onclick=e=>{{B.classList.toggle('mono');const m=B.classList.contains('mono');e.currentTarget.setAttribute('aria-pressed',m);e.currentTarget.textContent=m?'النص بالألوان':'النص بدون ألوان'}};
</script></body></html>'''
open('/home/claude/mulk/index.html','w').write(html)
print(len(html))
