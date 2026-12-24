import numpy as np, cv2, potrace
def trace(mask, scale=1.0, ox=0, oy=0):
    bm=potrace.Bitmap(~mask.astype(bool)); pl=bm.trace(turdsize=40, alphamax=1.0, opticurve=True, opttolerance=0.3)
    f=lambda p:f'{p.x*scale+ox:.2f} {p.y*scale+oy:.2f}'
    d=[]
    for c in pl:
        d.append('M'+f(c.start_point))
        for s in c.segments:
            if s.is_corner: d.append('L'+f(s.c)+'L'+f(s.end_point))
            else: d.append('C'+f(s.c1)+' '+f(s.c2)+' '+f(s.end_point))
        d.append('Z')
    return ''.join(d)
def layers(img, up=8):
    a=cv2.resize(np.asarray(img.convert('RGB')),None,fx=up,fy=up,interpolation=cv2.INTER_CUBIC).astype(int)
    mx=a.max(2); sat=mx-a.min(2)
    blk=(mx<110)&(sat<60)
    near=cv2.dilate(blk.astype('uint8'),np.ones((2*up+1,2*up+1),'uint8'))>0
    return blk, (mx>=110)&(mx<215)&(sat<40)&~near
