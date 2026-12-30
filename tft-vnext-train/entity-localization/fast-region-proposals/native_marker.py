"""Optional parity-preserving opt-in implementation for existing marker classifier.
Compile source locally with cc -O3 -std=c11 -fPIC -shared region_stats.c -o region_stats.so -lm.
Only load your trusted, locally compiled library. No runtime compiler or network dependency.
"""
import ctypes,importlib.util
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent

def load_backend(so):
    backend=ctypes.CDLL(str(Path(so).resolve()))
    fn=backend.region_stats_rgb8
    p=np.ctypeslib.ndpointer(dtype=np.uint8,ndim=3,flags='C_CONTIGUOUS')
    q=np.ctypeslib.ndpointer(dtype=np.int32,ndim=2,flags='C_CONTIGUOUS')
    z=np.ctypeslib.ndpointer(dtype=np.float32,ndim=2,flags='C_CONTIGUOUS')
    fn.argtypes=[p,ctypes.c_int,ctypes.c_int,q,ctypes.c_int,z];fn.restype=ctypes.c_int
    spec=importlib.util.spec_from_file_location('_native_marker_isolated',P.parent/'optimization/code/optimized_proposals_v2.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    ref=mod.region_features
    def region(rgb,boxes,raw):
        h,w=rgb.shape[:2]
        if rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3 or h*w>2500000:return ref(rgb,boxes,raw)
        b=np.asarray(boxes,dtype=np.float64).reshape(-1,4).copy();b[:,::2]=np.clip(b[:,::2],0,w);b[:,1::2]=np.clip(b[:,1::2],0,h)
        bb=np.ascontiguousarray(b,dtype=np.int32);out=np.zeros((len(bb),8),np.float32)
        if len(bb) and fn(np.ascontiguousarray(rgb),h,w,bb,len(bb),out)!=0:return ref(rgb,boxes,raw)
        return out
    mod.region_features=region
    return mod
