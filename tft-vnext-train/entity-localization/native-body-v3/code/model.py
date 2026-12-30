"""Marker-independent multiscale body candidates. Integral high/low texture descriptors + learned objectness."""
import hashlib,json,math,time
from functools import lru_cache
from pathlib import Path
import joblib
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent
VERSION='original-procedural-multiscale-objectness/1'
ANCHORS=((24,38),(34,55),(45,69),(57,85),(73,103),(92,135),(125,173),(173,230),(228,300),(57,52),(85,75),(125,115))
@lru_cache(maxsize=8)
def windows(w,h):
 scale=h/720.;arr=[]
 for bx,by in ANCHORS:
  bw=max(12,round(bx*scale));bh=max(15,round(by*scale));stepx=max(7,round(bw*.28));stepy=max(8,round(bh*.25))
  xx=np.arange(0,w-bw+1,stepx);yy=np.arange(0,h-bh+1,stepy)
  x,y=np.meshgrid(xx,yy);x=x.ravel();y=y.ravel()
  arr.append(np.stack((x,y,x+bw,y+bh),1))
 return np.concatenate(arr).astype(np.int32)
def integral(a):
 p=np.cumsum(a,axis=1,dtype=np.float32);s=np.zeros((a.shape[0]+1,a.shape[1]+1),np.float32);np.cumsum(p,axis=0,out=s[1:,1:]);return s
def mean(ii,b):
 x,y,u,v=b.T;den=np.maximum(1,(u-x)*(v-y));return ((ii[v,u]-ii[y,u]-ii[v,x]+ii[y,x])/den).astype(np.float32)
def get_features(rgb,boxes=None):
 h,w=rgb.shape[:2];b=windows(w,h) if boxes is None else np.asarray(boxes,dtype=np.int32)
 x,y,u,v=b.T;bw=u-x;bh=v-y
 small=np.stack([x+bw//4,y+bh//4,u-bw//4,v-bh//4],1)
 outer=np.stack([np.maximum(0,x-bw//5),np.maximum(0,y-bh//6),np.minimum(w,u+bw//5),np.minimum(h,v+bh//6)],1)
 center=np.stack([x+bw//3,y+bh//6,u-bw//3,v-bh//6],1)
 top=np.stack([x,y,u,y+bh//3],1);middle=np.stack([x,y+bh//3,u,y+2*bh//3],1);bottom=np.stack([x,y+2*bh//3,u,v],1)
 left=np.stack([x,y,x+bw//3,v],1);right=np.stack([x+2*bw//3,y,u,v],1)
 f=[np.log(bw/h+.001),np.log(bh/h+.001),bw/bh]
 raw=rgb.astype(np.float32)/255; lum=raw.mean(2);sat=raw.max(2)-raw.min(2)
 gx=np.abs(np.diff(lum,axis=1,append=lum[:,-1:]));gy=np.abs(np.diff(lum,axis=0,append=lum[-1:,:]))
 # Texture, local contrast, silhouette-center vs surround; no color-bar requirement/position shortcuts.
 edge=gx+gy
 for z in (lum,sat,gx,gy,edge,lum*lum):
  ii=integral(z);a=mean(ii,b);o=mean(ii,outer);s=mean(ii,small);c=mean(ii,center)
  f.extend((a,o,s,c,s-a,a-o,c-a,mean(ii,top)-mean(ii,bottom),mean(ii,middle)-a,mean(ii,left)-mean(ii,right)))
 return np.stack(f,1).astype(np.float32),b
def ious(a,b):
 if not len(b):return np.zeros((len(a),0),np.float32)
 a=a[:,None,:];b=b[None,:,:]
 inter=np.maximum(0,np.minimum(a[:,:,2],b[:,:,2])-np.maximum(a[:,:,0],b[:,:,0]))*np.maximum(0,np.minimum(a[:,:,3],b[:,:,3])-np.maximum(a[:,:,1],b[:,:,1]))
 area=(a[:,:,2]-a[:,:,0])*(a[:,:,3]-a[:,:,1]);area2=(b[:,:,2]-b[:,:,0])*(b[:,:,3]-b[:,:,1]);return inter/np.maximum(1,area+area2-inter)
def nms(boxes,scores,threshold=.47,cap=80):
 order=np.argsort(-scores,kind='stable');out=[]
 while len(order) and len(out)<cap:
  j=order[0];out.append(int(j))
  if len(order)==1:break
  order=order[1:];order=order[ious(boxes[order],boxes[j:j+1])[:,0]<=threshold]
 return np.array(out,dtype=np.int32)
def predict_array(rgb,artifact):
 f,b=get_features(rgb);s=artifact['classifier'].predict_proba(f)[:,1]
 # Preselection by fixed synthetic threshold; cap high proposals deliberately for candidate reviewer.
 ids=np.flatnonzero(s>=artifact['threshold'])
 if not len(ids):return []
 ids=ids[np.argsort(-s[ids],kind='stable')[:1000]]
 selected=ids[nms(b[ids],s[ids],artifact['nms'],artifact['cap'])]
 return [dict(source_body_xyxy=b[i].tolist(),score=float(s[i]),marker_independent=True,evidence_status='unreviewed_candidate',entity_kind='unknown',occupancy='unknown',identity=None) for i in selected]
