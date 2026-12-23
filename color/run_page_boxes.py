import sys,json,time,traceback
sys.path.insert(0,'/home/claude/color')
import imgboxes as I
res={};bad={}
ps=[int(a) for a in sys.argv[1:]]
for p in ps:
    n=p-580;t=time.time()
    try:
        bx,off,pitch=I.page_boxes(p,f'/tmp/allpg/c{n}.png');res[p]=bx;print(p,len(bx),round(time.time()-t,1),flush=True)
    except Exception as e:
        bad[p]=repr(e)[:200];print(p,'FAIL',repr(e)[:200],flush=True)
json.dump({'res':res,'bad':bad},open(f'/tmp/allpg/bx_{ps[0]}.json','w'),ensure_ascii=False)
