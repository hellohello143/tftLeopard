"""Tiny star-shape candidates within an externally verified rank-marker crop.
Spatial repetitions alone do not prove a unit's rank."""
from PIL import Image,ImageDraw
import numpy as np
from scipy import ndimage as nd
from math import sin,cos,pi
def _template():
    im=Image.new('L',(21,21),0);pts=[]
    for i in range(10):
        a=i*pi/5-pi/2;r=10 if i%2==0 else 4.1;pts.append((10+r*cos(a),10+r*sin(a)))
    ImageDraw.Draw(im).polygon(pts,fill=255);return np.asarray(im)>0
def locate(im,*,verified_rank_region=False):
    if not verified_rank_region:return []
    a=np.asarray(im.convert('RGB')).astype(np.int16);h,w=a.shape[:2]
    if w<10 or h<6 or max(w,h)>240:return []
    r,g,b=a.transpose(2,0,1);template=_template();out=[]
    masks=[('gold',(r>130)&(g>106)&(r-b>38)&(g-b>24)),('bright_neutral',(np.min(a,2)>142)&(np.max(a,2)-np.min(a,2)<75))]
    for color,mask in masks:
        lab,n=nd.label(mask,structure=np.ones((3,3),bool))
        for sl in nd.find_objects(lab):
            if sl is None:continue
            y,x=sl;bw=x.stop-x.start;bh=y.stop-y.start
            if not (5<=bw<=32 and 5<=bh<=32 and .63<=bw/bh<=1.55):continue
            comp=mask[sl];fit=np.array(Image.fromarray((comp*255).astype(np.uint8)).resize((21,21),Image.Resampling.NEAREST))>127
            shapescore=float((fit&template).sum()/max(1,(fit|template).sum()))
            if shapescore<.59:continue
            out.append(dict(local_bbox_xyxy=[x.start,y.start,x.stop,y.stop],appearance=color,shape_score=round(shapescore,3),canonical_rank=None))
    return sorted(out,key=lambda q:q['local_bbox_xyxy'][0])
