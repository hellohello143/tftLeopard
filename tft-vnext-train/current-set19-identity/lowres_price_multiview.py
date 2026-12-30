"""Research tiny price read across bounded native pixel perturbations.
Only complete tokens, consensus, no fuzzy symbol cleanup or majority despite dissent.
"""
from collections import Counter
from PIL import Image
def read_price_views(im,bb,ocr):
 l,t,r,b=bb;w,h=im.size;crops=[]
 for dx in (-1,0,1):
  box=(l+dx,t,r+dx,b)
  if box[0]>=0 and box[2]<=w and box[3]<=h:crops.append(im.crop(box))
 tokens=[]
 for c in crops:
  tokens.append(ocr.price(c))
  # second view of same pixels is correlated; never call this independent proof.
  tokens.append(ocr.price(c.resize((c.width*2,c.height*2),Image.Resampling.NEAREST)))
 votes=Counter(v for v in tokens if v is not None)
 # unanimous valid complete tokens, >=2 valid view reads; reject conflict.
 return next(iter(votes)) if len(votes)==1 and max(votes.values())>=2 else None
