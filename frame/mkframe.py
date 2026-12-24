# Empty book frames (odd/even page), sura banner and verse marker, cut from the author's Juz Amma pages.
from PIL import Image, ImageDraw
import numpy as np
from scipy import ndimage
O='/home/claude/pg_orig/'
def flood_blank(a, seed, box):
    x0,y0,x1,y1=box; x0=max(x0,0); y0=max(y0,0); sub=a[y0:y1,x0:x1]
    barrier=(sub.max(2)<110)&((sub.max(2)-sub.min(2))<40)
    lab,_=ndimage.label(~barrier); l=lab[seed[1]-y0,seed[0]-x0]
    reg=lab==l; sub[reg]=255; return a
def frame(n, marg):
    im=Image.open(O+f'{n}.webp').convert('RGB'); d=ImageDraw.Draw(im)
    d.rectangle((84,96,1231,2017),fill='white')                       # text area
    d.rectangle((1299,0,1312,2079),fill='white'); d.rectangle((0,0,13,2079),fill='white')  # paper edge outside the border
    for x0,x1 in [(115,375),(933,1193)]:                               # the two tabs
        d.rounded_rectangle((x0+5,14,x1-5,86),radius=13,fill='white')
    x0,y0,x1,y1=marg; d.rounded_rectangle((x0+5,y0+5,x1-5,y1-5),radius=9,fill='white')   # juz/hizb box
    a=np.array(im.convert('L')); reg=a[1980:2080,560:760]<100; cols=np.where(reg.sum(0)>35)[0]+560
    d.rounded_rectangle((cols[0]+6,2012,cols[-1]-6,2060),radius=8,fill='white')      # page number box
    return im, (cols[0],cols[-1])
fo,po=frame(3,(1231,424,1296,507)); fe,pe=frame(4,(14,422,80,504)); print('pnum box',po,pe)
fo.save('frame_odd.png'); fe.save('frame_even.png')
# banner from page 2 (Naba)
im=np.array(Image.open(O+'2.webp').convert('RGB'))
B=(108,126,1224,264); b=im[B[1]:B[3],B[0]:B[2]].copy()
h,w=b.shape[:2]; flood_blank(b,(w//2,h//2),(0,0,w,h))
b2=Image.fromarray(b); d=ImageDraw.Draw(b2)
Image.fromarray(b).save('banner_raw.png'); print('banner',w,h)
# verse marker
m=np.array(Image.open(O+'4.webp').convert('RGB'))[160:234,116:176].copy()
Image.fromarray(m).save('marker_raw.png')
# clean the cartouche fully and blank the two numbers
b=np.array(Image.open('banner_raw.png').convert('RGB')).astype(int)
h,w=b.shape[:2]; bar=(b.max(2)<110)&((b.max(2)-b.min(2))<40)
lab,_=ndimage.label(~bar); reg=lab==lab[h//2,w//2]; reg=ndimage.binary_dilation(reg,iterations=2)&(b.max(2)>60)
b[reg]=255; bi=Image.fromarray(b.astype('uint8')); d=ImageDraw.Draw(bi)
for x0,x1 in [(112,166),(950,1006)]:
    a=np.array(bi.convert('L'))[70:110,x0:x1]<120
    ys,xs=np.where(a); d.rectangle((x0+xs.min()-2,70+ys.min()-2,x0+xs.max()+2,70+ys.max()+2),fill='white'); print('num box',x0+xs.min(),70+ys.min(),x0+xs.max(),70+ys.max())
bi.save('banner.png')
mk=Image.open('marker_raw.png').convert('RGB'); d=ImageDraw.Draw(mk); a=np.array(mk.convert('L'))
d.ellipse((15,23,45,51),fill='white'); mk.save('marker.png')
