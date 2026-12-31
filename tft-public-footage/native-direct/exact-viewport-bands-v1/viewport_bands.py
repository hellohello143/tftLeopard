"""Exact 2x Lanczos bands for bounded dedicated native stage-track viewport worker."""
from pathlib import Path
import hashlib,sys,time
from PIL import Image,__version__ as PIL_VERSION

P=Path(__file__).resolve().parent.parent
PINS={
    "native720_viewport_exact.py":"82048529bd00088d89ff357888af6f6b03ce31d8f495ccec53ce28bee7368c9e",
    "exact-geometry-quantiles-v1/worker.py":"07391abdf51e51a07c6f3c8844eec09d0bac8f56286e48d336020be3f9e7aa37",
    "exact-geometry-quantiles-v1/hud_roi_quantiles_v1.py":"aadf5c0ea4d41cdb00458c030ba3b85de7cac1ec4aaefb35c1cc2e05135e9db5"
}
class ExactBands:
    """One short-lived normalization view; no cross-frame cache or model state."""
    size=(1280,720)
    width,height=size
    mode="RGB"
    def __init__(self,source):
        if not self.supported(source):raise ValueError("unsupported exact-2x source")
        self._source=source;self._strips={};self._complete=None
    @staticmethod
    def supported(source):
        return PIL_VERSION=="13.0.0" and isinstance(source,Image.Image) and source.mode=="RGB" and source.size==(2560,1440)
    def _band(self,start,end):
        key=(start,end)
        if key not in self._strips:
            # Preserve full source filter support. Do not crop before Lanczos.
            self._strips[key]=self._source.resize((1280,end-start),Image.Resampling.LANCZOS,box=(0,start*2,2560,end*2))
        return self._strips[key]
    def _full(self):
        if self._complete is None:self._complete=self._source.resize(self.size,Image.Resampling.LANCZOS)
        return self._complete
    def convert(self,mode=None,*args,**kwargs):
        if mode=="RGB" and not args and not kwargs:return self
        return self._full().convert(mode,*args,**kwargs)
    def crop(self,box=None):
        # PIL accepts fractional/over-edge boxes; defer those uncommon cases.
        if box is not None and len(box)==4 and all(type(v) is int for v in box):
            l,y,r,Y=box
            if 0<=l<r<=1280 and 0<=y<Y<=720:
                if Y<=128:return self._band(0,128).crop(box)
                if y>=512:return self._band(512,720).crop((l,y-512,r,Y-512))
        return self._full().crop(box)
    def resize(self,size,resample=None,box=None,reducing_gap=None):
        # Exact existing second panel-band normalization. Its bilinear support
        # starts near y574; y512 leaves 62 normalized rows before that boundary.
        if size==(640,73) and resample==Image.Resampling.BILINEAR and box==(0,574,1280,720) and reducing_gap is None:
            return self._band(512,720).resize(size,resample,box=(0,62,1280,208))
        return self._full().resize(size,resample,box,reducing_gap)

def paired():
    for n,pin in PINS.items():
        if hashlib.sha256((P/n).read_bytes()).hexdigest()!=pin:raise RuntimeError("frozen dependency mismatch: "+n)
    sys.path.insert(0,str(P));sys.path.insert(0,str(P/"exact-geometry-quantiles-v1"))
    import native720_viewport_exact as exact
    import native720_viewport_router as vp
    from worker import paired as backend_pair
    _,backend=backend_pair()
    def baseline(im,declared_viewport=None):
        return exact.predict_with(im,backend,declared_viewport)
    def candidate(im,declared_viewport=None):
        if not ExactBands.supported(im):return baseline(im,declared_viewport)
        t=time.perf_counter_ns();r=exact.route(im,declared_viewport)
        if not r['eligible']:return vp.empty(r['reason'],r,t)
        q=r['source_viewport_xyxy']
        if q==[0,0,2560,1440]:norm=ExactBands(im)
        else:
            # Same exact route and normalization as the frozen worker, no
            # second route pass or regional optimization for other rectangles.
            inner=exact.rgb_crop(im,q)
            norm=inner if r['exact_1280_pixels'] else inner.resize((1280,720),Image.Resampling.LANCZOS)
        z=backend(norm);assert z['status']=='research_candidate_only';fields={}
        for f,a in z['fields'].items():
            aa=[]
            for e in a['attempts']:
                b=e.get('roi');aa.append({'source_roi_xyxy':vp.source_box(b,q) if b is not None else None,'normalized_evidence':e})
            fields[f]={'value':a['value'],'roi':vp.source_box(a['roi'],q),'reason':a['reason'],'attempts':aa,'normalized_roi_xyxy':a['roi'],'accepted_game_state':None}
        return {'status':'research_candidate_only','source_route':r,'fields':fields,'normalized_model_output':{k:v for k,v in z.items() if k not in ('elapsed_ms','phase_ms')},'game_state':None,'elapsed_ms':(time.perf_counter_ns()-t)/1e6}
    return baseline,candidate
