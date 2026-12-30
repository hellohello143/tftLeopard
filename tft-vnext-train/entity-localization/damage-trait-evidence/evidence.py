"""Scene-dependent geometry and cautious printed text proposals. Never writes game state."""
import hashlib,io,json
from PIL import Image,ImageOps
from pathlib import Path
from damage import locate as damage,read_number
from tooltips import locate as panels,armory_icons
import numpy as np
def strict_text(crop,reader):
    if reader is None:return None
    if crop.width<5 or crop.height<4:return None
    a=reader.read(crop);b=reader.read(ImageOps.autocontrast(ImageOps.grayscale(crop)).convert('RGB'))
    x=a[0].strip();y=b[0].strip()
    if min(a[1],b[1])>=.89 and len(x)>1 and x.casefold()==y.casefold():return x
    return None
def line_boxes(im,bb):
    l,t,r,b=bb
    if r-l<20 or b-t<8:return []
    crop=np.asarray(im.crop(bb).convert('RGB')).astype(float);lum=crop.mean(2)
    p=(lum>95).mean(1);active=p>.025;d=np.diff(np.r_[False,active,False].astype(np.int8))
    return [[l,max(t,t+x-1),r,min(b,t+y+1)] for x,y in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)) if 3<=y-x<=max(20,(b-t)*.25)]
def run(im,reader=None):
    rr=damage(im)
    for row in rr:row['printed_numeric_candidate']=read_number(im,row['number_bbox_candidate'],reader) if reader else None
    ps=panels(im)
    for p in ps:
        p['printed_title_candidate']=strict_text(im.crop(p['title_bbox_candidate']),reader)
        p['footer_text_candidate']=strict_text(im.crop(p['footer_text_region']),reader)
        p['body_lines_candidate']=[dict(bbox_xyxy=bb,text_candidate=strict_text(im.crop(bb),reader)) for bb in line_boxes(im,p['body_text_region'])[:16]]
    return dict(damage_rows=rr,tooltip_candidates=ps,armory_icon_candidates=armory_icons(im),canonical_state=None,state_write=False)
