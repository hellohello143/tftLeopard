"""One exact local panel geometry buffer change; no deployed policy modification."""
import hashlib,inspect,sys
from pathlib import Path
from types import FunctionType,SimpleNamespace
import numpy as np
HERE=Path(__file__).resolve().parent
DIRECT=HERE.parent
PINS={'native720_viewport_exact.py':'82048529bd00088d89ff357888af6f6b03ce31d8f495ccec53ce28bee7368c9e',
'native720_stage_track_fallback.py':'09779cf1f2018b0ec8c2fd01988f7bfd5c4d941344ead069f1b2501a185ee71c',
'native720_exact_speed.py':'9b4c708bf49593e17ca3abad2c24fa3d2efdebbb9ff124dfeecbc3b60e53f20d',
'lowres_exact_geometry.py':'96c17daaa82a3aa885097449ac2e2c33e7fe36c3a5a4be79c476ad7048e0f4f0'}
def verify():
    for n,h in PINS.items():
        if hashlib.sha256((DIRECT/n).read_bytes()).hexdigest()!=h:raise ValueError('source pin mismatch '+n)
def deltas(a):
    """a is finite float32 RGB [0,1] from the unchanged 640x73 panel band.
    Original np.diff(...,prepend=...) prepends identical first row/col.
    Form the same subtract/abs operations using exactly one temporary array.
    No arithmetic reassociation or changed feature/reduction order.
    """
    d=np.empty_like(a)
    d[:,0,:]=0
    np.subtract(a[:,1:,:],a[:,:-1,:],out=d[:,1:,:])
    np.abs(d,out=d)
    dx=np.maximum(np.maximum(d[:,:,0],d[:,:,1]),d[:,:,2])
    d[0,:,:]=0
    np.subtract(a[1:,:,:],a[:-1,:,:],out=d[1:,:,:])
    np.abs(d,out=d)
    dy=np.maximum(np.maximum(d[:,:,0],d[:,:,1]),d[:,:,2])
    return dx,dy
OLD="xd=np.abs(np.diff(a,axis=1,prepend=a[:,:1]));yd=np.abs(np.diff(a,axis=0,prepend=a[:1]));dx=np.maximum(np.maximum(xd[:,:,0],xd[:,:,1]),xd[:,:,2]);dy=np.maximum(np.maximum(yd[:,:,0],yd[:,:,1]),yd[:,:,2])"
def panel_pair():
    verify();sys.path.insert(0,str(DIRECT))
    import lowres_exact_geometry as geom
    old=geom.panel_candidates_roi_fast
    source=inspect.getsource(old)
    if source.count(OLD)!=1:raise ValueError('frozen panel arithmetic changed')
    ns=dict(old.__globals__,exact_deltas=deltas)
    exec(compile(source.replace(OLD,'dx,dy=exact_deltas(a)'),'<pinned exact panel delta binding>','exec'),ns)
    return old,ns[old.__name__]
def bind(fn,**deps):
    return FunctionType(fn.__code__,dict(fn.__globals__,**deps),fn.__name__,fn.__defaults__,fn.__closure__)
def paired():
    old,new=panel_pair()
    import native720_viewport_exact as vp
    import native720_exact_speed as base
    import native720_stage_track_fallback as track
    # One dedicated process, single shared existing model/session policy.
    vp.configure()
    b=bind(base.predict_fast_base_exact,panel_candidates_roi_fast=new)
    c=bind(base.predict_coin_guarded_exact,predict_fast_base_exact=b)
    g=bind(base.predict,predict_coin_guarded_exact=c)
    t=bind(track.predict,base=SimpleNamespace(predict=g))
    return vp.predict,lambda im:vp.predict_with(im,t),old,new
