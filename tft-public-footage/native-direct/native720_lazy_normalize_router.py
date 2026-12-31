"""Exact high-raster LANCZOS stripe normalization with real-pixel fallback.
Only explicit proven 1920/2560/3840 full-inner sizes use lazy bands. Other
scales retain full normalization. No fabricated/dummy middle pixels ever.
Same exact viewport router + frozen stage-track backend.
"""
from __future__ import annotations
import time
import numpy as np
from PIL import Image
import native720_viewport_exact as viewport
import native720_viewport_router as vp
import native720_stage_track_fallback as track
F=vp.F
SUPPORTED={(1920,1080),(2560,1440),(3840,2160)}
BANDS=((0,128),(530,720))
class LazyNormalized:
    """Duck-typed RGB PIL view. Unrecognized access materializes the real full
    1280×720 source resize. No placeholder pixels or unsafe clipping.
    """
    size=(1280,720);width=1280;height=720;mode='RGB'
    def __init__(self,source):
        if source.size not in SUPPORTED or source.mode!='RGB':raise ValueError('unproven source size/mode')
        self.source=source;self.bands={};self.full=None;self.full_fallback_requests=[]
    def materialize(self,why):
        self.full_fallback_requests.append(why)
        if self.full is None:self.full=self.source.resize(self.size,Image.Resampling.LANCZOS)
        return self.full
    def band(self,lo,hi):
        if self.full is not None:return self.full.crop((0,lo,1280,hi))
        key=(lo,hi)
        if key not in self.bands:
            w,h=self.source.size;self.bands[key]=self.source.resize((1280,hi-lo),Image.Resampling.LANCZOS,box=(0,lo*h/720,w,hi*h/720))
        return self.bands[key]
    def convert(self,mode='RGB',*args,**kwargs):
        if mode=='RGB' and not args and not kwargs:return self
        return self.materialize('convert').convert(mode,*args,**kwargs)
    def crop(self,b=None):
        if b is not None and len(b)==4 and all(isinstance(x,(int,np.integer)) for x in b):
            x,y,X,Y=map(int,b)
            if 0<=x<=X<=1280 and 0<=y<=Y<=720:
                for lo,hi in BANDS:
                    if lo<=y<=Y<=hi:return self.band(lo,hi).crop((x,y-lo,X,Y-lo))
        return self.materialize('crop_outside_proven_bands').crop(b)
    def resize(self,size,resample=None,box=None,reducing_gap=None):
        # This exact lower-band request is the pinned panel-candidate path.
        # Bottom band has 44 original normalized predecessor pixels before
        # the first queried row; bilinear filter support is contained.
        if tuple(size)==(640,73) and resample==Image.Resampling.BILINEAR and box is not None and tuple(box)==(0,574,1280,720) and reducing_gap is None:
            return self.band(530,720).resize(size,resample,box=(0,44,1280,190))
        return self.materialize('resize_unrecognized').resize(size,resample,box,reducing_gap)
    def __array__(self,dtype=None,copy=None):
        a=np.asarray(self.materialize('array'),dtype=dtype);return a.copy() if copy else a
    def __getattr__(self,name):
        if name.startswith('_'):raise AttributeError(name)
        return getattr(self.materialize('other_image_access:'+name),name)
    def audit(self):return {'mode':'exact_source_lanczos_bands','bands_materialized':[list(k) for k in self.bands],'full_normalization_materialized':self.full is not None,'full_fallback_requests':list(self.full_fallback_requests)}

def predict_with(im,fn,declared_viewport=None):
    t=time.perf_counter_ns();r=viewport.route(im,declared_viewport)
    if not r['eligible']:
        z=vp.empty(r['reason'],r,t);z['normalization_audit']={'mode':'not_routed'};return z
    q=r['source_viewport_xyxy'];inner=im if q==[0,0,im.width,im.height] and im.mode=='RGB' else viewport.rgb_crop(im,q)
    if r['exact_1280_pixels']:norm=inner;mode='exact_original_1280'
    elif inner.size in SUPPORTED:norm=LazyNormalized(inner);mode='lazy'
    else:norm=inner.resize((1280,720),Image.Resampling.LANCZOS);mode='full_unproven_scale'
    z=fn(norm);assert z['status']=='research_candidate_only';fields={}
    for f,a in z['fields'].items():
        aa=[]
        for e in a['attempts']:
            b=e.get('roi');aa.append({'source_roi_xyxy':vp.source_box(b,q) if b is not None else None,'normalized_evidence':e})
        fields[f]={'value':a['value'],'roi':vp.source_box(a['roi'],q),'reason':a['reason'],'attempts':aa,'normalized_roi_xyxy':a['roi'],'accepted_game_state':None}
    audit=norm.audit() if mode=='lazy' else {'mode':mode,'full_normalization_materialized':mode=='full_unproven_scale'}
    return {'status':'research_candidate_only','source_route':r,'fields':fields,'normalized_model_output':{k:v for k,v in z.items() if k not in ('elapsed_ms','phase_ms')},'normalization_audit':audit,'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t)/1e6}

def predict(im,declared_viewport=None):return predict_with(im,track.predict,declared_viewport)
def configure():track.configure();return predict
