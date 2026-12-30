"""Vectorized math-equivalent selection ring primitive, research only."""
from itertools import product
import numpy as np
from selection_ring_candidate import COS,SIN
GRIDS=np.array(list(product((-.10,0,.10),(-.12,0,.12),(.35,.48,.62),(.30,.42,.55))),dtype=np.float64)
def rank_contact_vector(mask,bbox,point):
 if not (isinstance(bbox,(tuple,list)) and len(bbox)==4 and isinstance(point,(tuple,list)) and len(point)==2):return None
 l,t,r,b=[float(v) for v in bbox];cx,cy=map(float,point)
 if not np.isfinite([l,t,r,b,cx,cy]).all() or not (0<=l<r<=mask.shape[1] and 0<=t<b<=mask.shape[0]):return None
 bw=r-l;bh=b-t
 if not 10<=bw<=160 or not 10<=bh<=260:return None
 x0=cx+GRIDS[:,0]*bw;y0=cy+GRIDS[:,1]*bw;rx=np.maximum(3.,bw*GRIDS[:,2]);ry=np.maximum(1.8,rx*GRIDS[:,3])
 planes=[];valid=np.ones(len(rx),dtype=bool)
 for scale in (.93,1.,1.07,.58,1.40):
  xx=np.rint(x0[:,None]+rx[:,None]*COS[None,:]*scale).astype(int)
  yy=np.rint(y0[:,None]+ry[:,None]*SIN[None,:]*scale).astype(int)
  valid&=((xx>=0)&(xx<mask.shape[1])&(yy>=0)&(yy<mask.shape[0])).all(1)
  planes.append(mask[np.clip(yy,0,mask.shape[0]-1),np.clip(xx,0,mask.shape[1]-1)])
 if not valid.any():return None
 hits=np.maximum.reduce(planes[:3]);coverage=hits.mean(1).astype(float);contrast=coverage-np.maximum(planes[3].mean(1),planes[4].mean(1)).astype(float);q=(hits.reshape(-1,4,8).mean(2)>=.50).sum(1)
 quality=coverage*np.maximum(0,contrast);quality[~valid]=-np.inf;i=int(np.argmax(quality))
 return {'ring_center_xy':[round(float(x0[i]),3),round(float(y0[i]),3)],'ring_radii_xy':[round(float(rx[i]),3),round(float(ry[i]),3)],'angular_support':float(coverage[i]),'annular_contrast':float(contrast[i]),'supported_quadrants':int(q[i]),'heuristic_quality':float(quality[i])}
