"""Enable exact per-frame OCR cache only after the frozen dim recovery starts."""
from pathlib import Path
import hashlib,sys
from types import FunctionType
P=Path(__file__).resolve().parent.parent
CACHE=P/'exact-frame-ocr-cache-v1'
CACHE_SHA='6d772ba0c08aca2577d0ccedaf3aebd4fa2944b136acb3fd287e65df3557088c'
if hashlib.sha256((CACHE/'frame_reader.py').read_bytes()).hexdigest()!=CACHE_SHA:raise RuntimeError("unexpected exact frame reader dependency")
sys.path.insert(0,str(CACHE))
from frame_reader import FrameReader,PINS

class RecoveryReader(FrameReader):
    def begin_recovery(self):
        s=self._active.get()
        if s is None:raise RuntimeError("recovery outside frame scope")
        s.enabled=True

def wrap_brighten(brighter,reader):
    def recover(*args,**kwargs):
        # A successful frozen transformation returned: recovery was already
        # requested by the frozen dim policy. No new scene or threshold gate.
        image=brighter(*args,**kwargs)
        reader.begin_recovery()
        return image
    return recover

def trio():
    for name,pin in PINS.items():
        if hashlib.sha256((P/name).read_bytes()).hexdigest()!=pin:raise RuntimeError("frozen dependency mismatch: "+name)
    sys.path.insert(0,str(P))
    import lowres_dim_exposure_v2 as dim
    import predictor_v2 as pp
    from compact_pp_worker import CompactPPReader
    dim.configure()
    old=pp.pp_reader()
    if type(old) is not CompactPPReader:raise RuntimeError("unexpected compact reader")
    reader=RecoveryReader(old)
    pp.pp_reader=lambda:reader
    # Only the recovery-transform symbol is locally bound. The entire frozen
    # dim function bytecode, dependencies, policy and evidence remain unchanged.
    recover=FunctionType(dim.predict.__code__,dict(dim.predict.__globals__,brighter=wrap_brighten(dim.brighter,reader)),dim.predict.__name__,dim.predict.__defaults__,dim.predict.__closure__)
    def run(im,arm):
        with reader.scope(arm==1) as stats:
            out=(recover if arm==2 else dim.predict)(im)
        return out,stats
    return tuple((lambda im,arm=arm:run(im,arm)) for arm in range(3))
