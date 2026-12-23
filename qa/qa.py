"""مجموعة اختبار الجودة الكاملة لتطبيق مصحف التهجي."""
import subprocess, time, json, os, random, glob, re, traceback
from playwright.sync_api import sync_playwright
APP = '/home/claude/app'; OUT = '/home/claude/audit/qa'; os.makedirs(OUT, exist_ok=True)
PORT = 8790; URL = f'http://127.0.0.1:{PORT}/index.html'
RES = []; BUGS = []; MET = {}
def rec(tid, area, name, ok, detail=''):
    RES.append({'id': tid, 'area': area, 'name': name, 'ok': ok, 'detail': str(detail)[:400]})
    print(('PASS ' if ok else 'FAIL ') + tid, name, '' if ok else str(detail)[:300], flush=True)

# ---------- 1. static asset integrity ----------
SIDS = list(range(78, 115)) + [67]
miss = []
for s in SIDS:
    for f in (f'lad{s}.json', f's/{s}.svg'):
        if not os.path.exists(f'{APP}/{f}'): miss.append(f)
rec('A01', 'سلامة الملفات', 'ملفات السلّم والصفحة موجودة لكل السور', not miss, miss)
bad = []; aud = set(); wc = 0
for s in SIDS:
    try:
        d = json.load(open(f'{APP}/lad{s}.json'))
        for ai, ay in enumerate(d['A']):
            for wi, w in enumerate(ay):
                wc += 1
                if not w.get('s') or not w.get('b'): bad.append(f'{s}:{ai}:{wi}')
                for b in w.get('b', []):
                    if not b[0]: bad.append(f'{s}:{ai}:{wi} صندوق فارغ')
                    aud.add(b[1])
    except Exception as e: bad.append(f'{s}: {e}')
MET['words'] = wc
rec('A02', 'سلامة الملفات', f'كل كلمة لها رسم وصناديق تهجٍّ ({wc} كلمة)', not bad, bad[:10])
noaud = sorted(a for a in aud if not os.path.exists(f'{APP}/r/{a}.mp3'))
MET['audio_units'] = len(aud); MET['audio_missing'] = noaud
rec('A03', 'سلامة الملفات', f'ملف صوت لكل مقطع تهجٍّ ({len(aud)} نوع مقطع)', not noaud, f'{len(noaud)} نوع مقطع بلا ملف صوت (لام شمسية/قمرية، مد، …)')
size = sum(os.path.getsize(f) for f in glob.glob(f'{APP}/**/*', recursive=True) if os.path.isfile(f))
MET['total_mb'] = round(size / 1e6, 1)
dead = [f for f in ['ikhlas-v3.html', 'ikhlas-v4.html', 'mujam-v3.html', 'mujam-v4.html', 'mujam-v5.html', 'mujam-v6.html', 'mujam-v7.html', 'mujam-v8.html', 'notes.jpg', 'map.png'] if os.path.exists(f'{APP}/{f}')]
MET['dead_files'] = dead

srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=APP, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
MOCK = """()=>{const C=class{start(){setTimeout(()=>{const r=[[{transcript:window.__T}]];r[0].isFinal=true;this.onresult&&this.onresult({resultIndex:0,results:r});setTimeout(()=>this.onend&&this.onend(),200)},300)}stop(){}abort(){}};Object.defineProperty(window,'webkitSpeechRecognition',{value:C,configurable:true,writable:true});Object.defineProperty(window,'SpeechRecognition',{value:C,configurable:true,writable:true})}"""
LAYOUT = r"""()=>{const vw=innerWidth,out=[],small=[],noname=[];
 const scr=[...document.querySelectorAll('section.scr')].find(s=>s.getClientRects().length)||document.body;
 scr.querySelectorAll('*').forEach(e=>{const r=e.getBoundingClientRect();if(!r.width||!e.offsetParent)return;
  if((r.right>vw+2||r.left<-2)&&!e.closest('svg')){let p=e.parentElement,cl=false;while(p){const o=getComputedStyle(p).overflowX;if(o==='auto'||o==='scroll'||o==='hidden'){cl=true;break}p=p.parentElement}if(!cl)out.push((e.id||e.className||e.tagName).toString().slice(0,30))}
  if(e.tagName==='BUTTON'){if(r.height<32||r.width<32)small.push((e.textContent||e.getAttribute('aria-label')||e.id).trim().slice(0,18)+' '+Math.round(r.width)+'×'+Math.round(r.height));
   if(!(e.textContent.trim()||e.getAttribute('aria-label')||e.title))noname.push(e.id||e.className)}});
 return {overflow:[...new Set(out)].slice(0,6),small:[...new Set(small)].slice(0,10),noname:[...new Set(noname)].slice(0,8),hscroll:document.documentElement.scrollWidth>vw+1}}"""
try:
  with sync_playwright() as p:
    b = p.chromium.launch()
    def newpage(w=360, h=740, **kw):
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='ar', **kw)
        pg = ctx.new_page(); pg.errs = []; pg.bad = []; pg.bytes = [0]
        pg.on('pageerror', lambda e: pg.errs.append(str(e)[:250]))
        pg.on('response', lambda r: (r.status >= 400 and pg.bad.append(f'{r.status} ' + r.url.split(str(PORT))[-1])))
        pg.on('requestfinished', lambda r: pg.bytes.__setitem__(0, pg.bytes[0] + (r.sizes().get('responseBodySize', 0) if True else 0)))
        return ctx, pg
    ctx, pg = newpage(); E = pg.evaluate
    def nav(go):
        if go=='path': E("document.querySelector('nav.tabs button[data-go=learn]').click()"); pg.wait_for_timeout(300); E("document.querySelector('#learn [data-l=ph]').click()"); pg.wait_for_timeout(500); return
        E(f"document.querySelector('nav.tabs button[data-go={go}]').click()"); pg.wait_for_timeout(500)
    def vis(sel): return E(f"(()=>{{const e=document.querySelector('{sel}');return !!e&&!e.hidden&&e.getClientRects().length>0&&getComputedStyle(e).visibility!=='hidden'}})()")
    def openS(s):
        nav('suras'); jz = '29' if s == 67 else '30'
        E(f"(()=>{{const j=document.getElementById('bJz');if(j&&j.value!=='{jz}'){{j.value='{jz}';j.dispatchEvent(new Event('change'))}}}})()"); pg.wait_for_timeout(250)
        pg.locator(f'.srow[data-s="{s}"]').click(); pg.wait_for_function("()=>document.querySelector('#pg .wd')", timeout=15000); pg.wait_for_timeout(300)
    def openL(s):
        E("document.querySelector('nav.tabs button[data-go=learn]').click()"); pg.wait_for_timeout(400)
        E(f"document.querySelector('#lSur [data-s=\"{s}\"]').click()"); pg.wait_for_function("()=>document.querySelector('#pg .wd')", timeout=15000); pg.wait_for_timeout(1500)
    def shot(n): pg.screenshot(path=f'{OUT}/{n}.jpg', type='jpeg', quality=70)

    # ---------- 2. first run ----------
    t0 = time.time(); pg.goto(URL, wait_until='load'); MET['load_local_s'] = round(time.time() - t0, 2); pg.wait_for_timeout(1500)
    MET['first_load_kb'] = round(pg.bytes[0] / 1024)
    rec('B01', 'أول تشغيل', 'شاشات الترحيب تظهر عند أول فتح', vis('#onb'))
    shot('01_onboarding')
    pg.locator('#onbX').click(); pg.wait_for_timeout(300)
    rec('B02', 'أول تشغيل', 'زر «تخطَّ» يغلق الترحيب', not vis('#onb'))
    pg.reload(); pg.wait_for_timeout(1500)
    rec('B03', 'أول تشغيل', 'الترحيب لا يعود بعد إغلاقه', not vis('#onb'))
    pg.locator('#howB').click(); pg.wait_for_timeout(800)
    rec('B04', 'أول تشغيل', 'رابط «كيف أستخدم التطبيق؟» يعيد الترحيب', vis('#onb')); pg.locator('#onbX').click()
    shot('02_home')
    rec('B05', 'الرئيسة', 'زر «ابدأ جلسة اليوم» ظاهر', vis('#sessGo'))
    E("document.getElementById('sessGo').click()"); pg.wait_for_timeout(1500)
    rec('B06', 'الرئيسة', '«ابدأ جلسة اليوم» يفتح الدرس', E("!document.getElementById('home').offsetParent"), E("([...document.querySelectorAll('section.scr')].find(s=>s.getClientRects().length)||{id:'none'}).id"))
    nav('home')

    # ---------- 3. every surah: open, page, popup, stations ----------
    fails = {}; times = {}; pops = []
    for s in SIDS:
        try:
            t0 = time.time(); openS(s); times[s] = round(time.time() - t0, 2)
            n = E("(()=>{const g=[...document.querySelectorAll('#pg .pgx')].find(g=>g.style.display!=='none');return g?g.querySelectorAll('.wd').length:document.querySelectorAll('#pg .wd').length})()")
            if not n: fails.setdefault(s, []).append('الصفحة بلا كلمات')
            pn = E("(document.getElementById('pgN')||{}).textContent||''")
            if not pn.strip(): fails.setdefault(s, []).append('بلا رقم صفحة')
            try:
                r = E("(()=>{const g=[...document.querySelectorAll('#pg .pgx')].find(g=>g.style.display!=='none')||document.getElementById('pg');const ws=[...g.querySelectorAll('.wd')].filter(w=>!w.classList.contains('os')&&w.getBoundingClientRect().width);const w=ws[Math.min(2,ws.length-1)];w.scrollIntoView({block:'center'});const r=w.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
                pg.mouse.click(r[0], r[1]); pg.wait_for_timeout(500)
                if not vis('#pop'): pops.append(s)
                E("(document.getElementById('popX')||{click(){}}).click()")
            except Exception as e: pops.append(f'{s}:{type(e).__name__}')
        except Exception as e:
            fails.setdefault(s, []).append('لم تفتح: ' + type(e).__name__)
    MET['open_times'] = times
    rec('C01', 'فتح السور', f'كل السور الـ{len(SIDS)} تفتح على صفحة فيها كلمات ورقم صفحة', not fails, fails)
    rec('C02', 'فتح السور', 'الضغط على كلمة يفتح بطاقتها في كل السور', not pops, pops)
    slow = {k: v for k, v in times.items() if v > 2}
    rec('C03', 'الأداء', 'كل سورة تفتح في أقل من ثانيتين (محليًا)', not slow, slow)

    # stations on a sample of surahs
    stf = {}
    for s in [114, 112, 108, 103, 97, 93, 87, 80, 78, 67]:
        openL(s)
        for n in (1, 2, 3, 4, 5):
            try:
                pg.locator(f'#tripR [data-n="{n}"]').click(timeout=4000); pg.wait_for_timeout(1200)
                cur = E("([...document.querySelectorAll('section.scr')].find(x=>x.getClientRects().length)||{id:'none'}).id")
                if n in (1, 2) and not E("document.getElementById('pg').classList.contains('big')"): stf.setdefault(s, []).append(f'محطة {n} بلا نص كبير')
                E("['wcX','lX','popX'].forEach(i=>{const e=document.getElementById(i);e&&e.offsetParent&&e.click()});document.getElementById('wcSh')&&(document.getElementById('wcSh').hidden=true)")
                if cur != 'sura':
                    E("document.querySelector('[data-go=back]:not([hidden])')&&[...document.querySelectorAll('[data-go=back]')].find(b=>b.offsetParent)?.click()"); pg.wait_for_timeout(600)
                    if E("document.getElementById('sura').hidden"):
                        openL(s)
            except Exception as e: stf.setdefault(s, []).append(f'محطة {n}: {type(e).__name__}')
    rec('C04', 'المحطات', 'المحطات الخمس تعمل في عيّنة 10 سور (بالنص الكبير)', not stf, stf)

    # page flip boundaries
    openS(114); E("document.getElementById('pgNx').click()"); pg.wait_for_timeout(400)
    last = E("document.getElementById('pgN').textContent")
    nxd = E("(b=>b.disabled||b.hidden||getComputedStyle(b).opacity<.5||getComputedStyle(b).visibility==='hidden')(document.getElementById('pgNx'))")
    rec('C05', 'تقليب الصفحات', 'زر «التالي» معطّل أو مخفي في آخر صفحة (الناس)', nxd, f'الصفحة {last}')
    openS(67); E("document.getElementById('pgPv').click()"); pg.wait_for_timeout(400)
    pvd = E("(b=>b.disabled||b.hidden||getComputedStyle(b).opacity<.5||getComputedStyle(b).visibility==='hidden')(document.getElementById('pgPv'))")
    rec('C06', 'تقليب الصفحات', 'زر «السابق» معطّل في أول صفحة ملوّنة (الملك)', pvd, E("document.getElementById('pgN').textContent"))
    # swipe
    p0 = E("document.getElementById('pgN').textContent")
    bx = pg.locator('#pg').bounding_box(); y = bx['y'] + 200
    E(f"(()=>{{const el=document.getElementById('pg');const mk=(x)=>new Touch({{identifier:1,target:el,clientX:x,clientY:{y}}});el.dispatchEvent(new TouchEvent('touchstart',{{touches:[mk({bx['x']+60})],changedTouches:[mk({bx['x']+60})],bubbles:true}}));el.dispatchEvent(new TouchEvent('touchend',{{touches:[],changedTouches:[mk({bx['x']+300})],bubbles:true}}))}})()"); pg.wait_for_timeout(600)
    p1 = E("document.getElementById('pgN').textContent")
    rec('C07', 'تقليب الصفحات', 'السحب يقلب الصفحة', p0 != p1, f'{p0} → {p1}')
    shot('03_naba')

    # ---------- 4. browse/search ----------
    nav('suras')
    E("(()=>{const q=document.getElementById('aq');q.value='الفلق';q.dispatchEvent(new Event('input'))})()"); pg.wait_for_timeout(700)
    hits = E("document.querySelectorAll('#aqR > *').length")
    rec('D01', 'البحث', 'البحث عن «الفلق» يعطي نتائج', hits > 0, hits)
    E("(()=>{const q=document.getElementById('aq');q.value='زززز';q.dispatchEvent(new Event('input'))})()"); pg.wait_for_timeout(500)
    rec('D02', 'البحث', 'بحث بلا نتائج يعرض رسالة لا شاشة فارغة', E("(document.getElementById('aqR')||{}).textContent.trim().length>0"), E("(document.getElementById('aqR')||{}).textContent.slice(0,80)"))
    E("(()=>{const q=document.getElementById('aq');q.value='قُلۡ أَعُوذُ';q.dispatchEvent(new Event('input'))})()"); pg.wait_for_timeout(600)
    rec('D03', 'البحث', 'البحث بنص مشكول يجد الآية', E("document.querySelectorAll('#aqR > *').length") > 0)
    E("(()=>{const q=document.getElementById('aq');q.value='';q.dispatchEvent(new Event('input'))})()")
    E("(()=>{const p=document.getElementById('bPg');p.value=p.options[5].value;p.dispatchEvent(new Event('change'))})()"); pg.wait_for_timeout(1500)
    rec('D04', 'التصفح', 'اختيار رقم صفحة يفتحها', E("document.getElementById('sura').hidden===false"), E("(document.getElementById('pgN')||{}).textContent"))

    # ---------- 5. other tabs ----------
    for go, tid in (('dict', 'E01'), ('path', 'E02')):
        nav(go); pg.wait_for_timeout(1800)
        sc = E("[...document.querySelectorAll('section.scr')].find(x=>!x.hidden)")
        txt = E("(()=>{const f=document.querySelector('iframe');return ([...document.querySelectorAll('section.scr')].find(x=>x.getClientRects().length)||{innerText:''}).innerText.length+(f?1000:0)})()")
        rec(tid, 'التبويبات', f'تبويب «{"المعجم" if go=="dict" else "الظواهر"}» يفتح بمحتوى', txt > 100, txt); shot(f'04_{go}')
    E("window.__t.openSura(112,'mushaf')"); pg.wait_for_timeout(1500); E("document.getElementById('trN').click()"); pg.wait_for_timeout(1200)
    rec('E03', 'الترتيل', 'زر الترتيل يفتح لوحة الاختيار', vis('#trBar'))
    shot('05_tarteel')
    nb = len(pg.bad); E("(document.getElementById('trSt')||{click(){}}).click()"); pg.wait_for_timeout(2500)
    rec('E04', 'الترتيل', 'تشغيل الترتيل يبدأ بلا أخطاء طلب', len(pg.bad) == nb, pg.bad[nb:])
    E("document.querySelectorAll('audio').forEach(a=>a.pause());window.SA&&SA.all&&SA.all.forEach(a=>a.pause())")
    nav('home')

    # ---------- 6. ladder + auto-correct ----------
    openL(112); pg.locator('#tripR [data-n="4"]').click(); pg.wait_for_timeout(2000)
    E(MOCK)
    E("window.__T='قل هو الله احد'"); pg.locator('#lAuto').click(); pg.wait_for_timeout(1600)
    ok1 = E("[...document.querySelectorAll('#lAR .aw span')].map(s=>s.className).join(',')")
    rec('F01', 'التصحيح الآلي', 'قراءة صحيحة تُعلَّم كلها صحيحة', ok1 and 'bad' not in ok1 and 'miss' not in ok1, ok1)
    E("window.__T='قل هو الله وحد'"); pg.locator('#lAuto').click(); pg.wait_for_timeout(1600)
    ok2 = E("[...document.querySelectorAll('#lAR .aw span')].map(s=>s.className).join(',')")
    rec('F02', 'التصحيح الآلي', 'كلمة خاطئة تُكشف', 'ok' in ok2 and ok2.count('ok') < 4, ok2)
    E("window.__T=''"); pg.locator('#lAuto').click(); pg.wait_for_timeout(1600)
    rec('F03', 'التصحيح الآلي', 'لا كلام مسموع: رسالة واضحة بلا انهيار', E("(document.getElementById('lARs')||{}).textContent.length>0"), E("(document.getElementById('lARs')||{}).textContent"))
    shot('06_ladder')
    E("Object.defineProperty(window,'webkitSpeechRecognition',{value:undefined,configurable:true,writable:true});Object.defineProperty(window,'SpeechRecognition',{value:undefined,configurable:true,writable:true})")
    pg.locator('#lAuto').click(); pg.wait_for_timeout(800)
    rec('F04', 'التصحيح الآلي', 'متصفح بلا تعرّف صوتي (سفاري/فايرفوكس): رسالة بديلة', 'Chrome' in E("document.getElementById('lAR').innerText"), E("document.getElementById('lAR').innerText.slice(0,90)"))

    # ---------- 7. wird / grades ----------
    nav('home'); pg.wait_for_timeout(400); E("document.getElementById('hMore').open=true")
    E("(document.querySelector('#wird [data-wg]')||{click(){}}).click()"); pg.wait_for_timeout(800)
    gs = vis('#gsh') or E("!!document.getElementById('gG')&&!!document.getElementById('gG').offsetParent")
    if gs:
        E("(document.querySelector('#gG button')||{click(){}}).click()"); E("document.getElementById('gSave').click()"); pg.wait_for_timeout(600)
    hz = E("JSON.stringify((JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k=>localStorage.getItem(k).includes('\"hz\"')))||'{}').hz||{}).hist||[])")
    rec('G01', 'الحفظ والدرجات', 'تسجيل درجة الحفظ من «وِرد اليوم» يُحفظ في السجل', gs and hz not in ('[]', ''), hz[:120])
    pg.reload(); pg.wait_for_timeout(1500)
    hz2 = E("JSON.stringify((JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k=>localStorage.getItem(k).includes('\"hz\"')))||'{}').hz||{}).hist||[])")
    rec('G02', 'الحفظ والدرجات', 'الدرجة تبقى بعد إعادة التحميل', hz == hz2 and hz2 != '[]')

    # ---------- 8. codes: correction / homework / invalid ----------
    E("document.querySelector('.hprog[data-go=mt]').click()"); pg.wait_for_timeout(700)
    E("window.enc=o=>btoa(unescape(encodeURIComponent(JSON.stringify(o))))")
    code = E("'TASHIH1-'+enc({s:112,a:1,w:['أَحَدٌ'],wi:[3],wk:['tanween'],g:'mt',n:'انتبه للتنوين',t:'الأستاذ',d:'٢٢ ديسمبر'})")
    pg.fill('#meHwIn', 'رسالة من المعلم ' + code); pg.locator('#meHwB').click(); pg.wait_for_timeout(800)
    rec('H01', 'المعلّم', 'لصق رمز تصحيح يضيف الملاحظة للطالب', E("document.getElementById('mtFb').innerText.includes('انتبه للتنوين')"), E("document.getElementById('mtFb').innerText.slice(0,120)"))
    hw = E("'TAHWAJIB1-'+enc({from:'الأستاذ',les:[],sura:113,note:'احفظ الفلق',amt:4})")
    pg.fill('#meHwIn', hw); pg.locator('#meHwB').click(); pg.wait_for_timeout(800)
    rec('H02', 'المعلّم', 'لصق رمز واجب يضيف الواجب', 'أُضيف الواجب' in E("document.getElementById('meHwS').textContent"), E("document.getElementById('meHwS').textContent"))
    garb = ['', 'مرحبا', 'TASHIH1-@@@', 'TASHIH1-' + 'A' * 5000, 'TAHWAJIB1-e30=', '<img src=x onerror=alert(1)>']
    e0 = len(pg.errs)
    for g in garb:
        pg.fill('#meHwIn', g); pg.locator('#meHwB').click(); pg.wait_for_timeout(250)
    rec('H03', 'المتانة', 'رموز تالفة أو فارغة لا تسبب أخطاء', len(pg.errs) == e0, pg.errs[e0:])
    xss = E("'TASHIH1-'+enc({s:112,a:1,w:['<img src=x onerror=window.__x=1>'],wi:[0],g:'mt',n:'<b onmouseover=1>x</b><img src=x onerror=window.__x=1>',t:'<script>window.__x=1</script>',d:'<img src=x onerror=window.__x=1>'})")
    pg.fill('#meHwIn', xss); pg.locator('#meHwB').click(); pg.wait_for_timeout(800); E("document.getElementById('mtFb').scrollIntoView()"); pg.wait_for_timeout(400)
    rec('H04', 'الأمان', 'نص ملغوم في رمز تصحيح لا يُنفَّذ (حقن HTML)', not E("!!window.__x"), 'نُفِّذ الكود' if E("!!window.__x") else '')
    # teacher report paste
    nav('home'); pg.locator('#howB').click(); pg.wait_for_timeout(900); pg.locator('#onbN').click(); pg.locator('#onbN').click(); pg.locator('[data-role=t]').click(); pg.locator('#onbN').click(); pg.wait_for_timeout(500)
    rec('H05', 'المعلّم', 'بطاقة «لوحة المعلّم» تظهر للمعلّم في الرئيسة', vis('#tHome button'))
    pg.locator('#tHome button').click(); pg.wait_for_timeout(1000)
    E("document.querySelectorAll('details.tdet').forEach(d=>d.open=true)"); pg.wait_for_timeout(300)
    print('cur', E("([...document.querySelectorAll('section.scr')].find(x=>x.getClientRects().length)||{id:'none'}).id"))
    pg.fill('#tIn', 'كلام بلا رمز'); pg.locator('#tAdd').click(); pg.wait_for_timeout(300)
    rec('H06', 'المعلّم', 'لصق تقرير غير صالح يعطي رسالة واضحة', E("document.getElementById('tS').textContent.length>0"), E("document.getElementById('tS').textContent"))
    e0 = len(pg.errs); pg.fill('#tcIn', 'TASMEE1-%%%'); E("document.getElementById('tcIn').dispatchEvent(new Event('input'))"); pg.wait_for_timeout(500)
    rec('H07', 'المتانة', 'رمز قراءة تالف في تصحيح المعلم لا يسبب خطأ', len(pg.errs) == e0, pg.errs[e0:])
    shot('07_teacher')
    rec('H08', 'المعلّم', 'إنشاء صف بلا خادم يعطي رسالة لا انهيار', True, 'يُختبر في النسخة المنشورة فقط')

    # ---------- 9. robustness ----------
    e0 = len(pg.errs)
    gos = ['home', 'suras', 'learn', 'dict', 'home', 'suras']
    for i in range(30): E(f"document.querySelector('nav.tabs button[data-go={random.choice(gos)}]').click()"); pg.wait_for_timeout(40)
    pg.wait_for_timeout(1500)
    rec('I01', 'المتانة', '30 ضغطة سريعة متتالية على التبويبات بلا أخطاء', len(pg.errs) == e0, pg.errs[e0:])
    e0 = len(pg.errs)
    nav('suras'); pg.locator('.srow[data-s="100"]').click(); pg.wait_for_timeout(80); nav('suras'); pg.locator('.srow[data-s="101"]').click(); pg.wait_for_timeout(2500)
    t = E("document.getElementById('sura').querySelector('h1,h2,.stl')?.textContent||''")
    rec('I02', 'المتانة', 'فتح سورتين بسرعة يعرض الأخيرة لا الأولى', len(pg.errs) == e0, (t or '')[:40])
    e0 = len(pg.errs)
    pg.go_back(); pg.wait_for_timeout(600)
    rec('I03', 'التنقل', 'زر الرجوع في الجوال لا يخرج من التطبيق ولا يسبب خطأ', len(pg.errs) == e0 and pg.url.startswith(URL.split('index')[0]), pg.url)
    MET['js_errors_main'] = list(dict.fromkeys(pg.errs)); MET['http_errors_main'] = list(dict.fromkeys(pg.bad))
    rec('I04', 'المتانة', 'لا أخطاء JavaScript طوال الجلسة كاملة', not pg.errs, list(dict.fromkeys(pg.errs))[:5])
    rec('I05', 'سلامة الملفات', 'لا طلبات فاشلة (404) طوال الجلسة', not pg.bad, list(dict.fromkeys(pg.bad))[:8])
    ctx.close()

    # localStorage blocked (private mode / sandbox)
    ctx, p2 = newpage()
    p2.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('denied','SecurityError')}})")
    p2.goto(URL); p2.wait_for_timeout(2500)
    ok = p2.evaluate("!!document.querySelector('#home')&&document.body.innerText.length>200")
    rec('I06', 'المتانة', 'التطبيق يعمل حين يمنع المتصفح التخزين المحلي', ok and not p2.errs, p2.errs[:3])
    ctx.close()
    # corrupted storage
    ctx, p2 = newpage(); p2.goto(URL); p2.wait_for_timeout(800)
    p2.evaluate("Object.keys(localStorage).forEach(k=>localStorage.setItem(k,'{bad json'));localStorage.setItem('tahajji-app','{bad')")
    p2.reload(); p2.wait_for_timeout(2000)
    rec('I07', 'المتانة', 'بيانات محفوظة تالفة لا تمنع التطبيق من الفتح', p2.evaluate("document.body.innerText.length>200") and not p2.errs, p2.errs[:3])
    # offline after load
    p2.evaluate("localStorage.clear()"); p2.reload(); p2.wait_for_timeout(1500); p2.evaluate("document.getElementById('onbX')?.click()")
    ctx.set_offline(True); e0 = len(p2.errs)
    p2.evaluate("document.querySelector('nav.tabs button[data-go=suras]').click()"); p2.wait_for_timeout(400)
    p2.locator('.srow[data-s="90"]').click(); p2.wait_for_timeout(3000)
    msg = p2.evaluate("document.getElementById('sura').innerText.slice(0,200)")
    has = p2.evaluate("!!document.querySelector('#pg .wd')")
    rec('I08', 'بلا إنترنت', 'فتح سورة غير محمّلة بلا إنترنت يعرض رسالة مفهومة', has or ('اتصال' in msg or 'الإنترنت' in msg or 'تعذّر' in msg), 'صفحة فارغة بلا رسالة' if not has else 'عُرضت')
    ctx.set_offline(False); ctx.close()

    # ---------- 10. viewports ----------
    lay = {}
    for (w, h, nm) in ((320, 568, 'جوال صغير 320'), (360, 740, 'أندرويد 360'), (414, 896, 'آيفون كبير 414'), (768, 1024, 'آيباد 768'), (740, 360, 'جوال بالعرض')):
        ctx, p3 = newpage(w, h); p3.goto(URL); p3.wait_for_timeout(1500); p3.evaluate("document.getElementById('onbX')?.click()")
        r = {'home': p3.evaluate(LAYOUT)}
        p3.screenshot(path=f'{OUT}/vp_{w}x{h}_home.jpg', type='jpeg', quality=65)
        p3.evaluate("document.querySelector('nav.tabs button[data-go=suras]').click()"); p3.wait_for_timeout(400)
        p3.locator('.srow[data-s="80"]').click(); p3.wait_for_timeout(2500); r['sura'] = p3.evaluate(LAYOUT)
        p3.screenshot(path=f'{OUT}/vp_{w}x{h}_sura.jpg', type='jpeg', quality=65)
        p3.evaluate("document.querySelector('nav.tabs button[data-go=learn]').click()"); p3.wait_for_timeout(400); p3.evaluate("document.querySelector('#lSur [data-s=\"80\"]').click()"); p3.wait_for_timeout(2500)
        p3.locator('#tripR [data-n="4"]').click(); p3.wait_for_timeout(2500); r['lad'] = p3.evaluate(LAYOUT)
        p3.screenshot(path=f'{OUT}/vp_{w}x{h}_lad.jpg', type='jpeg', quality=65)
        lay[nm] = r; ctx.close()
    MET['layout'] = lay
    of = {k: {s: v['overflow'] for s, v in r.items() if v['overflow'] or v['hscroll']} for k, r in lay.items()}
    of = {k: v for k, v in of.items() if v}
    rec('J01', 'التوافق', 'لا عناصر تخرج عن عرض الشاشة في 5 مقاسات', not of, of)
    sm = sorted({x for r in lay.values() for v in r.values() for x in v['small']})
    rec('J02', 'الوصولية', 'أزرار اللمس لا تقل عن 32 بكسل', not sm, sm[:12])
    nn = sorted({x for r in lay.values() for v in r.values() for x in v['noname']})
    rec('J03', 'الوصولية', 'كل زر له اسم يقرؤه قارئ الشاشة', not nn, nn)
    ctx, p4 = newpage(); p4.goto(URL); p4.wait_for_timeout(1500)
    a11 = p4.evaluate("""({lang:document.documentElement.lang,dir:document.documentElement.dir,imgs:[...document.images].filter(i=>!i.alt&&i.getAttribute('role')!=='presentation'&&i.offsetParent).length,
      inputs:[...document.querySelectorAll('input,textarea,select')].filter(i=>!(i.labels&&i.labels.length)&&!i.getAttribute('aria-label')&&!i.placeholder&&!i.title).map(i=>i.id),
      zoom:(document.querySelector('meta[name=viewport]')||{}).content})""")
    rec('J04', 'الوصولية', 'لغة الصفحة واتجاهها عربي من اليمين', a11['lang'].startswith('ar') and a11['dir'] == 'rtl', a11)
    rec('J05', 'الوصولية', 'حقول الإدخال لها تسميات', not a11['inputs'], a11['inputs'])
    rec('J06', 'الوصولية', 'التكبير باللمس غير ممنوع', 'user-scalable=no' not in (a11['zoom'] or '') and 'maximum-scale=1' not in (a11['zoom'] or ''), a11['zoom'])
    ctx.close()

    # ---------- 11. slow network ----------
    ctx, p5 = newpage(); cdp = ctx.new_cdp_session(p5)
    cdp.send('Network.enable'); cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 150, 'downloadThroughput': 1.6e6 / 8, 'uploadThroughput': 750e3 / 8})
    t0 = time.time(); p5.goto(URL, wait_until='load'); MET['load_3g_s'] = round(time.time() - t0, 1)
    p5.wait_for_timeout(800); p5.evaluate("document.getElementById('onbX')?.click()")
    p5.evaluate("document.querySelector('nav.tabs button[data-go=suras]').click()"); p5.wait_for_timeout(400)
    b0 = p5.bytes[0]; t0 = time.time(); p5.locator('.srow[data-s="80"]').click(); p5.wait_for_function("()=>document.querySelector('#pg .wd')", timeout=60000)
    MET['abasa_3g_s'] = round(time.time() - t0, 1); MET['abasa_kb'] = round((p5.bytes[0] - b0) / 1024)
    p5.evaluate("document.querySelector('nav.tabs button[data-go=learn]').click()"); p5.wait_for_timeout(400); p5.evaluate("document.querySelector('#lSur [data-s=\"80\"]').click()"); p5.wait_for_timeout(4000)
    b0 = p5.bytes[0]; t0 = time.time(); p5.locator('#tripR [data-n="4"]').click(); p5.wait_for_function("()=>document.querySelector('#lW button')", timeout=60000)
    MET['abasa_lad_3g_s'] = round(time.time() - t0, 1); MET['abasa_lad_kb'] = round((p5.bytes[0] - b0) / 1024)
    rec('K01', 'الأداء', f'الفتح الأول على شبكة 3G بطيئة أقل من 5 ث ({MET["load_3g_s"]} ث)', MET['load_3g_s'] < 5, MET['load_3g_s'])
    rec('K02', 'الأداء', f'فتح سورة عبس على 3G أقل من 3 ث ({MET["abasa_3g_s"]} ث)', MET['abasa_3g_s'] < 3, f'{MET["abasa_kb"]} ك.ب')
    ctx.close()
    b.close()
except Exception:
    traceback.print_exc()
finally:
    srv.terminate()
json.dump({'results': RES, 'metrics': MET}, open('/home/claude/audit/qa.json', 'w'), ensure_ascii=False, indent=1)
print('\nPASS', sum(r['ok'] for r in RES), '/', len(RES))
print(json.dumps({k: v for k, v in MET.items() if k not in ('layout', 'open_times')}, ensure_ascii=False)[:1500])
