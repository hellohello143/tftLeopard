"""Procedurally calibrated patch quality scorer. Local input is RGB uint8."""
import numpy as np
def features(rgb,x,y):
    if y<7 or x<23 or x+23>=rgb.shape[1] or y+38>=rgb.shape[0]:return np.zeros(24,np.float32)
    tile=rgb[y-6:y+38,x-22:x+23].astype(np.float32)
    r,g,b=tile.transpose(2,0,1);lum=.3*r+.6*g+.1*b
    strip=tile[5:8,14:31]
    green=g-.55*r-.45*b; red=r-.6*g-.4*b
    hue=green if green[5:8,14:31].mean()>red[5:8,14:31].mean() else red
    c=np.argmax(hue[5:8,15:30].mean(1))+5;f=[]
    for lo,hi in ((13,32),(8,37)):
        z=hue[c,lo:hi];u=(hue[c-2,lo:hi]+hue[c+2,lo:hi])/2
        f.extend([z.mean()/100,(z-u).mean()/60,(z-u>7).mean(),np.abs(np.diff(z)).mean()/40])
    for dy in (-3,-2,1,2):
        above=lum[c+dy,12:33];f.extend([above.mean()/150,(above<75).mean()])
    gx=np.abs(np.diff(lum,axis=1,prepend=lum[:,:1]));gy=np.abs(np.diff(lum,axis=0,prepend=lum[:1]));eng=gx+gy
    for lo,hi in [(10,22),(22,38)]:
        core=eng[lo:hi,13:32].mean();side=(eng[lo:hi,:8].mean()+eng[lo:hi,-8:].mean())/2
        f.extend([core/55,(core-side)/35,(lum[lo:hi,13:32].std())/65,(np.abs(hue[lo:hi,13:32]).mean())/75])
    return np.asarray(f,np.float32)
def rescore(im,candidates,model,threshold,limit=8):
    pix=np.array(im.convert('RGB'));feats=[features(pix,*cand['source_ridge_point']) for cand in candidates]
    if not feats:return []
    prob=model.predict_proba(feats)[:,1];order=np.argsort(-prob,kind='stable')
    return [candidates[j] for j in order if prob[j]>=threshold][:limit]
