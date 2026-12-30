"""Training-free tiny digit silhouette templates from local general fonts.
Rank is not a calibrated probability. Use exact-token corroboration.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import numpy as np
FONTS=[
'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
'/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
'/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf',
'/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf',
'/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf',
'/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf',
]
def shape(a):
 a=np.asarray(a,dtype=np.float32)
 if a.ndim!=2:return None
 hi=float(np.percentile(a,95));lo=float(np.percentile(a,10))
 if hi-lo<35:return None
 z=np.clip((a-lo)/(max(hi-lo,1)),0,1)
 yy,xx=np.where(z>=.40)
 if len(xx)<4:return None
 if yy.max()-yy.min()<2 or xx.max()-xx.min()<1:return None
 im=Image.fromarray(np.uint8(z[yy.min():yy.max()+1,xx.min():xx.max()+1]*255))
 resized=ImageOps.contain(im,(12,12),Image.Resampling.LANCZOS)
 canvas=Image.new('L',(14,14));canvas.paste(resized,((14-resized.width)//2,(14-resized.height)//2))
 v=np.asarray(canvas,dtype=np.float32).ravel()/255;return v/max(float(np.linalg.norm(v)),1e-8)
class TinyDigits:
 def __init__(self):
  bank=[];targets=[];self.fonts=[]
  for p in FONTS:
   if not Path(p).exists():continue
   self.fonts.append(p);font=ImageFont.truetype(p,48)
   for d in range(10):
    im=Image.new('L',(70,70));draw=ImageDraw.Draw(im);draw.text((6,2),str(d),font=font,fill=255)
    bb=im.getbbox();im=im.crop(bb)
    for h in (4,5,6,7,8,10):
     for stretch in (.78,1.0,1.22):
      w=max(2,round(h*im.width/im.height*stretch))
      for dx in (0,1):
       c=Image.new('L',(w+4,h+4));c.paste(im.resize((w,h),Image.Resampling.LANCZOS),(1+dx,2))
       v=shape(c)
       if v is not None:bank.append(v);targets.append(d)
  self.bank=np.stack(bank);self.targets=np.array(targets)
 def rank(self,crop):
  a=np.asarray(crop.convert('RGB')).min(2)
  if float(np.percentile(a,95))<100:return None,0.,0.
  v=shape(a)
  if v is None:return None,0.,0.
  sim=self.bank@v;scores=np.array([sim[self.targets==d].max() for d in range(10)])
  order=np.argsort(-scores,kind='stable');d=int(order[0]);return d,float(scores[d]),float(scores[d]-scores[order[1]])
 def candidate(self,crop):
  d,s,m=self.rank(crop);return d if d is not None and 1<=d<=7 and s>=.85 and m>=.045 else None
