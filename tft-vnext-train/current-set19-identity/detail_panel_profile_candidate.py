"""Standard right-side detail panel appearance proposal, never a verified panel.

Builds a cheap source-native shape candidate from expected two distinct
horizontal HP/mana bar color bands and dark panel structure. May miss zero
mana/HP and alternate clients or mistake overlays; withheld is unknown.
Separate from manually gated frozen star-pip detector.
"""
import numpy as np
from shop_source_evidence import roi,digest
from auto_shop_geometry import native_xyxy
def max_run(mask):
    best=0
    for row in mask:
        z=np.concatenate(([False],row,[False])).astype(np.int8);d=np.diff(z);a=np.flatnonzero(d==1);b=np.flatnonzero(d==-1)
        if len(a):best=max(best,int(max(b-a)))
    return best
def propose_detail_panel(im,source_sha256,viewport=None):
    out={'source_sha256':source_sha256,'panel_candidate':None,'reviewed_visible_detail_panel':False,'status':'unsupported_native_layout'}
    if not digest(source_sha256):raise ValueError('source hash')
    w,h=im.size
    if (w,h) not in ((1280,720),(640,360)) or (viewport is not None and list(viewport)!=[0,0,w,h]):return out
    def grab(box):return np.asarray(im.crop(native_xyxy(box,w,h)).convert('RGB'),dtype=np.float32)
    hp=grab((1121,251,1279,266));mana=grab((1121,267,1279,281));body=grab((1120,293,1279,520))
    r,g,b=hp[:,:,0],hp[:,:,1],hp[:,:,2]
    hp_mask=(g>=r+18)&(g>=b+12)&(g>=85)
    r,g,b=mana[:,:,0],mana[:,:,1],mana[:,:,2]
    mana_mask=(b>=r+20)&(b>=g+8)&(b>=75)
    hp_support=max_run(hp_mask)/hp.shape[1];mana_support=max_run(mana_mask)/mana.shape[1]
    dark=float((body.max(2)<85).mean())
    out['structure_scores']={'hp_color_run_ratio':hp_support,'mana_color_run_ratio':mana_support,'dark_body_ratio':dark}
    if hp_support<.28 or mana_support<.12 or dark<.32:return out|{'status':'panel_structure_withheld'}
    box=native_xyxy((1114,119,1280,550),w,h)
    out['panel_candidate']=roi(im,box)
    out['status']='unconfirmed_standard_detail_profile'
    return out
