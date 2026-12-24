# Write the Madinah mushaf page number (582–604) into the page-number box of the author's Juz Amma pages (book pages 2–24).
from PIL import Image,ImageDraw,ImageFont
import numpy as np
F=ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf',44)
ar=lambda n:''.join('٠١٢٣٤٥٦٧٨٩'[int(c)] for c in str(n))
for n in range(2,25):
    im=Image.open(f'/home/claude/pg_orig/{n}.webp').convert('RGB');a=np.array(im.convert('L'))
    reg=a[1980:2080,560:760]<100;cols=np.where(reg.sum(0)>35)[0]+560
    x0,x1=cols[0],cols[-1];d=ImageDraw.Draw(im)
    d.rounded_rectangle((x0+6,2012,x1-6,2060),radius=8,fill='white')
    t=ar(n+580);bb=d.textbbox((0,0),t,font=F,direction='rtl')
    d.text(((x0+x1)/2-(bb[0]+bb[2])/2,2036-(bb[1]+bb[3])/2),t,font=F,fill='#1f1f1f',direction='rtl')
    im.save(f'/home/claude/app/pg/{n}.webp',quality=90)
