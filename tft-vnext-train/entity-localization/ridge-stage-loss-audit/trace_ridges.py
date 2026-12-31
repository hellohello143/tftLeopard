"""Introspection-only mirror of immutable fast_ridges score/prefilter/suppression."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
OX,OY,EX,EY=47,18,571,268

def score_map(im):
    w,h=im.size
    if w<480 or h<270 or w>800 or h>450 or abs(w/h-16/9)>.04:raise ValueError('unsupported frozen raster')
    norm=im.convert('RGB')
    if (w,h)!=(640,360):norm=norm.resize((640,360),Image.Resampling.BILINEAR)
    pix=np.asarray(norm.crop((OX,OY,EX,EY))).astype(np.float32)
    r,g,b=pix.transpose(2,0,1);lum=.3*r+.6*g+.1*b
    scores=np.full((EY-OY,EX-OX),-999.,np.float32)
    for chrom in [g-(.55*r+.45*b),r-(.6*g+.4*b)]:
        above=np.roll(chrom,2,axis=0);below=np.roll(chrom,-2,axis=0)
        ridge=np.clip(np.minimum(chrom-above,chrom-below),-25,100)
        flanks=np.maximum.reduce([np.roll(lum,2,axis=0),np.roll(lum,-2,axis=0)])
        intensity=np.clip(lum-flanks,-20,90)
        strength=np.maximum(ridge,0)+.29*np.maximum(intensity,0)
        for length in (13,21):
            coherent=nd.uniform_filter1d((ridge>6).astype(np.float32),length,axis=1)
            ave=nd.uniform_filter1d(strength,length,axis=1)
            color=nd.uniform_filter1d(chrom,length,axis=1)
            s=ave*(.4+.6*coherent)+np.minimum(np.maximum(color,0),100)*.15
            wings=(np.roll(ave,length,axis=1)+np.roll(ave,-length,axis=1))/2
            s-=.36*wings
            scores=np.maximum(scores,s)
    roi=np.zeros_like(scores,bool);roi[26-OY:259-OY,94-OX:523-OX]=1
    return scores,roi

def project(x,y,w,h):
    """Exact scalar projection from internal coordinates."""
    x+=OX;y+=OY
    bw=22+5*y/360;bh=25+9*y/360
    return [round((x-bw/2)*w/640),round((y+3)*h/360),round((x+bw/2)*w/640),round((y+3+bh)*h/360)]

def project_array(points,w,h):
    p=np.asarray(points,dtype=np.float64).reshape(-1,2);x=p[:,0]+OX;y=p[:,1]+OY
    bw=22+5*y/360;bh=25+9*y/360
    return np.rint(np.stack([(x-bw/2)*w/640,(y+3)*h/360,(x+bw/2)*w/640,(y+3+bh)*h/360],axis=1)).astype(np.int32)

def xy(mask):
    y,x=np.nonzero(mask);return np.stack((x,y),axis=1)

def trace(im):
    w,h=im.size;scores,roi=score_map(im);eligible=roi&(scores>12)
    peaks=eligible&(scores==nd.maximum_filter(scores,size=(5,15)))
    dense=xy(roi);threshold=xy(eligible);raw=xy(peaks)
    order=np.argsort(-scores[raw[:,1],raw[:,0]],kind='stable');retained=[]
    for i in order:
        x,y=map(int,raw[i])
        if any(abs(x-a)<14 and abs(y-b)<7 for a,b,_ in retained):continue
        retained.append((x,y,float(scores[y,x])))
    rows=[dict(body_xyxy=project(x,y,w,h),source_ridge_point=[round((x+OX)*w/640),round((y+OY)*h/360)],score=round(q,3),identity=None,holder=None,cell=None) for x,y,q in retained]
    stages=dict(dense_roi=project_array(dense,w,h),threshold_gt12=project_array(threshold,w,h),thresholded_local_max=project_array(raw,w,h),uncapped_duplicate_suppression=np.asarray([r['body_xyxy'] for r in rows],np.int32).reshape(-1,4))
    for cap in (40,16,8):stages[f'cap{cap}']=stages['uncapped_duplicate_suppression'][:cap]
    return rows,stages
