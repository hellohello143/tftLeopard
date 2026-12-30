"""Experimental carousel marker locator. It never recognizes scene, item, unit, or ownership."""
import argparse, json
import numpy as np
from scipy.ndimage import find_objects, label
from PIL import Image

VERSION = "carousel-offer-badges/0.1"
def locate(im, *, scene="unknown", top_k=32):
    if scene != "carousel_observed":
        return []
    w,h=im.size
    if abs(w/h-16/9)>.03: return []
    if w!=1280 or h!=720: im=im.resize((1280,720),Image.Resampling.BILINEAR)
    pix=np.asarray(im.convert("RGB"))
    # Only one channel pass over the draft arena; omit leaderboard, bottom overlay, and shop.
    xoff,yoff=160,45
    roi=pix[yoff:560,xoff:1110]; lum=(roi[...,0].astype(np.uint16)+2*roi[...,1].astype(np.uint16)+roi[...,2])>>2
    options=[]
    for ceil in (32,52,70):
        mask=lum<ceil
        seg,n=label(mask)
        for slices in find_objects(seg):
            if not slices: continue
            ys,xs=slices; hh=ys.stop-ys.start; ww=xs.stop-xs.start
            if not (14<=ww<=28 and 12<=hh<=27 and .83<=ww/hh<=1.5): continue
            patch=lum[slices]; fill=float((patch<ceil).mean())
            if fill<.64: continue
            cx=(xs.start+xs.stop)//2; cy=(ys.start+ys.stop)//2
            if cx<16 or cy<15 or cy>lum.shape[0]-43 or cx>lum.shape[1]-17:continue
            # Dark square with a slightly brighter interior eye and colorful badge immediately below.
            inner=patch[hh//3:2*hh//3,ww//4:3*ww//4]
            edge=np.concatenate((patch[:max(2,hh//5)].ravel(),patch[hh//4:3*hh//4,:max(2,ww//5)].ravel(),patch[hh//4:3*hh//4,-max(2,ww//5):].ravel()))
            a=float(inner.mean()-edge.mean())
            outside=np.concatenate((lum[cy-4:cy+4,xs.start-4:xs.start].ravel(),lum[cy-4:cy+4,xs.stop:xs.stop+4].ravel()))
            b=float(outside.mean()-edge.mean())
            lower=lum[cy+int(hh*.95):cy+int(hh*1.65),cx-7:cx+7]
            score=np.clip(a/25,0,1)*2+np.clip(b/65,0,1)+np.clip(lower.std()/32,0,1)+fill*.4-min(abs(ww/hh-1.1),1)
            if score<2.1: continue
            options.append((float(score),cx+xoff,cy+yoff,ww,hh))
    result=[]; seen=[]
    for score,x,y,bw,bh in sorted(options,reverse=True):
        if any((x-u)**2+(y-v)**2<100 for u,v in seen): continue
        seen.append((x,y)); result.append({"kind":"carousel_upper_badge_candidate","point_xy_px":[round(x*w/1280),round(y*h/720)],"bbox_xyxy_px":[round((x-bw/2)*w/1280),round((y-bh/2)*h/720),round((x+bw/2)*w/1280),round((y+bh/2)*h/720)],"rank_score":round(score,4),"unit_id":None,"item_id":None,"holder":None,"board_cell":None})
        if len(result)>=top_k: break
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("frame");p.add_argument("--scene",default="unknown",choices=["unknown","carousel_observed","combat","planning"]);args=p.parse_args()
    with Image.open(args.frame) as im: print(json.dumps({"version":VERSION,"frame_size":im.size,"scene":args.scene,"candidates":locate(im,scene=args.scene)}))
