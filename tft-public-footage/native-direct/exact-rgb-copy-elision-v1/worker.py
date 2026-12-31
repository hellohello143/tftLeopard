"""Read-only plain RGB Pillow same-mode copy elision. No deployed policy change."""
import hashlib,inspect,sys
from pathlib import Path
from types import FunctionType,SimpleNamespace
from PIL import Image
DIRECT=Path(__file__).resolve().parent.parent
PINS={'native720_viewport_exact.py':'82048529bd00088d89ff357888af6f6b03ce31d8f495ccec53ce28bee7368c9e','native720_stage_track_fallback.py':'09779cf1f2018b0ec8c2fd01988f7bfd5c4d941344ead069f1b2501a185ee71c','native720_exact_speed.py':'9b4c708bf49593e17ca3abad2c24fa3d2efdebbb9ff124dfeecbc3b60e53f20d','lowres_exact_geometry.py':'96c17daaa82a3aa885097449ac2e2c33e7fe36c3a5a4be79c476ad7048e0f4f0'}
def verify():
    for n,h in PINS.items():
        if hashlib.sha256((DIRECT/n).read_bytes()).hexdigest()!=h:raise ValueError('source mismatch')
def read_rgb(im):
    # Same-mode convert() normally copies a plain RGB Pillow image; all callers
    # use it for read-only crop/resize. Do not change any subtype/lazy behavior.
    return im if type(im) is Image.Image and im.mode=='RGB' else im.convert('RGB')
def transform(fn,old,new,**deps):
    s=inspect.getsource(fn)
    if s.count(old)!=1:raise ValueError('frozen call site changed')
    ns=dict(fn.__globals__,read_rgb=read_rgb,**deps)
    exec(compile(s.replace(old,new),'<pinned read-only RGB binding>','exec'),ns)
    return ns[fn.__name__]
def bind(fn,**deps):return FunctionType(fn.__code__,dict(fn.__globals__,**deps),fn.__name__,fn.__defaults__,fn.__closure__)
def panel_pair():
    verify();sys.path.insert(0,str(DIRECT))
    import lowres_exact_geometry as g
    a=g.panel_candidates_roi_fast
    return a,transform(a,"band=im.convert('RGB').resize","band=read_rgb(im).resize")
def paired():
    old,new=panel_pair()
    import native720_exact_speed as base
    import native720_stage_track_fallback as track
    import native720_viewport_exact as vp
    vp.configure()
    b=transform(base.predict_fast_base_exact,"image=image.convert('RGB')","image=read_rgb(image)",panel_candidates_roi_fast=new)
    c=bind(base.predict_coin_guarded_exact,predict_fast_base_exact=b)
    guard=bind(base.predict,predict_coin_guarded_exact=c)
    alt=bind(track.predict,base=SimpleNamespace(predict=guard))
    return vp.predict,lambda im:vp.predict_with(im,alt),old,new
