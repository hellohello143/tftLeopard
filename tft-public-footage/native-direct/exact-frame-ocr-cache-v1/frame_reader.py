"""Bounded exact-input memoization for a single call to the frozen compact PP reader."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass,field
from pathlib import Path
import hashlib,sys

P=Path(__file__).resolve().parent.parent
PINS={
    'lowres_dim_exposure_v2.py':'8a16ad731fda09b5bc1a8e4d5958a263d1f0c34cbbd8d02e71051c8091870fc0',
    'lowres_dim_exposure_candidate.py':'e64731f06c26ee153c1052cab25e41e19ba49371be380e2f412b8c83b597c66e',
    'lowres_stage_track_candidate.py':'d69593ddb8fcb8abb64112a5148c703cbef02e3060e978a8ecec0000ca30b448',
    'lowres_source_v32_exact.py':'703dc49347a68af371b7ceb1235b9189fd6bd549e4324d519725337fdd58d645',
    'compact_pp_worker.py':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca',
}
@dataclass
class ReadStats:
    logical_reads:int=0
    executed_reads:int=0
    hits:int=0
    bypasses:int=0
@dataclass
class _Scope:
    enabled:bool
    stats:ReadStats=field(default_factory=ReadStats)
    values:dict=field(default_factory=dict)
    key_bytes:int=0

class FrameReader:
    """Use only with a deterministic frozen RGB-converting reader in a dedicated process."""
    def __init__(self,reader,max_entries=128,max_key_bytes=2_000_000,max_entry_bytes=65_536):
        if min(max_entries,max_key_bytes,max_entry_bytes)<0:raise ValueError("negative cache bounds")
        self._reader=reader;self._max_entries=max_entries;self._max_key_bytes=max_key_bytes;self._max_entry_bytes=max_entry_bytes
        self._active=ContextVar("frame_reader",default=None)
    @contextmanager
    def scope(self,enabled):
        if self._active.get() is not None:raise RuntimeError("nested frame reader scope")
        s=_Scope(bool(enabled));token=self._active.set(s)
        try:yield s.stats
        finally:
            s.values.clear();s.key_bytes=0;self._active.reset(token)
    def read(self,im):
        s=self._active.get()
        if s is None:return self._reader.read(im)
        q=s.stats;q.logical_reads+=1
        if not s.enabled:
            q.executed_reads+=1;return self._reader.read(im)
        # The pinned CompactPPReader converts the input to RGB before any
        # resize/normalization. Match the entire canonical RGB raster exactly.
        # Size is part of the key and no hashes/approximate matches are trusted.
        n=im.width*im.height*3
        if 0<n<=self._max_entry_bytes:
            k=(im.size,im.convert("RGB").tobytes())
            if k in s.values:q.hits+=1;return s.values[k]
            if len(s.values)<self._max_entries and s.key_bytes+len(k[1])<=self._max_key_bytes:
                q.executed_reads+=1;v=self._reader.read(im)
                # Store completed immutable (text, confidence) results only.
                # Exceptions remain exceptions; they never become cache hits.
                if isinstance(v,tuple) and len(v)==2 and isinstance(v[0],str) and type(v[1]) is float:
                    s.values[k]=v;s.key_bytes+=len(k[1])
                return v
        q.bypasses+=1;q.executed_reads+=1
        return self._reader.read(im)

def paired():
    for name,pin in PINS.items():
        if hashlib.sha256((P/name).read_bytes()).hexdigest()!=pin:raise RuntimeError("frozen dependency mismatch: "+name)
    sys.path.insert(0,str(P))
    import lowres_dim_exposure_v2 as dim
    import predictor_v2 as pp
    from compact_pp_worker import CompactPPReader
    dim.configure()
    old=pp.pp_reader()
    if type(old) is not CompactPPReader:raise RuntimeError("unexpected compact reader")
    reader=FrameReader(old)
    # One-time dedicated process setup, no swapping live readers per frame.
    pp.pp_reader=lambda:reader
    def run(im,enabled):
        with reader.scope(enabled) as stats:
            result=dim.predict(im)
        return result,stats
    return (lambda im:run(im,False)),(lambda im:run(im,True))
