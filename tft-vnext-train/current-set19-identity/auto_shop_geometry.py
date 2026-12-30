"""Conservative offline fixed-profile localization and complete-token price OCR.

Only two supported exact native canvas sizes. Coordinates selected from a
predeclared standard shop profile and small global translation. No resampling
of input frame. OCR and icon descriptor may resize their own native crops.
Outputs proposals, never occupancy or ownership. No trusted identity promotion.
"""
import math,re,time
from pathlib import Path
import numpy as np
from PIL import Image
from shop_evidence_cascade import LineOCR
LEFT=(321,456,591,725,860)
BOUND=(318,453,588,723,858,993)
def native_xyxy(bb,w,h):
    return tuple(max(0,min(lim,round(p*lim/base))) for p,lim,base in zip(bb,(w,h,w,h),(1280,720,1280,720)))
def locate(im):
    w,h=im.size
    if (w,h) not in ((1280,720),(640,360)):return {'status':'unsupported_native_size','slots':[]}
    gray=np.asarray(im.convert('L'),dtype=np.float32)
    scale=w/1280
    def x(v): return int(round(v*scale))
    def y(v): return int(round(v*scale))
    # Dark divider support within the actual card body, not text/coins.
    # Prefer zero profile translation for ties and require dark divider
    # agreement at four of six known boundaries. No per-slot truth used.
    candidates=[]
    for dx in range(-4,5,2):
        for dy in range(-4,5,2):
            top,bottom=y(628+dy),y(687+dy)
            dark=[]
            for col in BOUND:
                xx=x(col+dx); vals=gray[top:bottom,max(0,xx-1):min(w,xx+2)]
                dark.append(float((vals<50).mean()) if vals.size else 0)
            support=sum(v>=.60 for v in dark)
            score=float(np.mean(dark))-.006*(abs(dx)+abs(dy))
            candidates.append((support,score,-abs(dx)-abs(dy),dx,dy))
    support,score,_,dx,dy=max(candidates)
    if support<4:return {'status':'divider_support_withheld','slot_dividers':support,'slots':[]}
    slots=[]
    for i,left in enumerate(LEFT):
        def rect(l,t,r,b):return native_xyxy((left+l+dx,t+dy,left+r+dx,b+dy),w,h)
        art=rect(2,621,126,693)
        name=rect(2,696,96,718)
        price=rect(116,698,128,716)
        icons=[rect(6,658,20,672),rect(6,675,20,689)]
        # A full dark/flat raster is not a visible shop and cannot establish an empty slot.
        a=np.asarray(im.crop(art).convert('RGB'),dtype=np.float32)
        slots.append({'slot':i,'art':art,'name':name,'price':price,'icons':icons,'dynamic_range':float(np.percentile(a,95)-np.percentile(a,5)),'visibility':'candidate_only'})
    if max(s['dynamic_range'] for s in slots)<30:return {'status':'flat_shop_region_withheld','slots':[]}
    return {'status':'localized_profile_candidate','native_size':[w,h],'translation_canonical_px':[dx,dy],'slot_dividers':support,'slots':slots}
class PriceOCR(LineOCR):
    def __init__(self):
        super().__init__()
        self.lib.TessBaseAPISetPageSegMode(self.obj,10)
    def price(self,crop):
        # No whitelist or digit extraction from mixed strings. If the entire
        # OCR line is not one valid shop-price digit, abstain.
        if float(np.percentile(np.asarray(crop.convert("RGB")).min(2),95))<125:return None
        text=self.read(crop)
        return int(text) if re.fullmatch(r'[1-7]',text.strip()) else None
