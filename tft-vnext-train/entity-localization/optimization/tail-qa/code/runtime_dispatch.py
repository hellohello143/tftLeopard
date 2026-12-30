"""Optional persistent immutable V2 entity runner with bounded exact-pixel candidate cache.
No disk cache, raw media retention, cross-source reuse, automatic facts or permissions.
Caller must independently verify source and reviewed geometry. Unsupported native dimensions withheld.
"""
from pathlib import Path
import sys,io,re,hashlib,json,collections,math
from types import MappingProxyType
import numpy as np
HERE=Path(__file__).resolve().parent;O=HERE.parents[1];V2=O.parent/'v2'
sys.path.insert(0,str(V2));sys.path.insert(0,str(O/'code'))
from weights import load
from optimized_proposals_v2 import detect_hybrid
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def valid(s):return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) is not None
def frame_hash(rgb):return sha_bytes(f'RGB:{rgb.shape[1]}x{rgb.shape[0]}:'.encode()+rgb.tobytes(order='C'))
class FrozenEntityRunner:
    def __init__(self,weights_path,weights_sha256,max_entries=32,max_cache_bytes=1_000_000):
        if not valid(weights_sha256) or not 0<=max_entries<=1024 or not 0<=max_cache_bytes<=16_000_000:raise ValueError('invalid pin/cache bounds')
        p=Path(weights_path)
        if not p.is_file() or p.stat().st_size>100_000_000:raise ValueError('weight artifact missing/oversized')
        b=p.read_bytes()
        if sha_bytes(b)!=weights_sha256:raise ValueError('weight hash mismatch')
        m,cut=load(io.BytesIO(b))
        if not math.isfinite(cut) or not 0<=cut<=1:raise ValueError('invalid model marker threshold')
        for forest in m.values():
            for k in ('ptr','feature','threshold','left','right','value'):
                getattr(forest,k).flags.writeable=False
        self._model=MappingProxyType(m);self._threshold=cut
        self.model_sha256=weights_sha256
        self.impl_sha256=sha_bytes((O/'code/optimized_proposals_v2.py').read_bytes())
        self.max_entries=max_entries;self.max_cache_bytes=max_cache_bytes
        self._cache=collections.OrderedDict();self.cache_bytes=0
        self.hits=0;self.misses=0;self.evictions=0
    def clear(self):
        self._cache.clear();self.cache_bytes=0
    def metrics(self):
        return dict(entries=len(self._cache),bytes=self.cache_bytes,hits=self.hits,misses=self.misses,evictions=self.evictions)
    def observe(self,rgb,*,source_sha256,profile_sha256,source_class,source_pts=None,grant_id=None,grant_check=None):
        if source_class not in ('generated_fixture','authorized_completed_local'):raise ValueError('invalid source class')
        if not valid(source_sha256) or not valid(profile_sha256):raise ValueError('unverified source/profile SHA')
        def auth():
            if source_class=='authorized_completed_local' and (not isinstance(grant_id,str) or not grant_id or grant_check is None or grant_check(source_sha256,grant_id) is not True):
                self.clear();raise PermissionError('active exact analyze_local grant not verified')
        auth()
        if not isinstance(rgb,np.ndarray) or rgb.shape!=(640,640,3) or rgb.dtype!=np.uint8:
            return dict(status='withheld',reason='unsupported_unvalidated_geometry',candidates=[],candidate_only=True,confirmed_gameplay=False,source_sha256=source_sha256,source_pts=source_pts,profile_sha256=profile_sha256,model_sha256=self.model_sha256,implementation_sha256=self.impl_sha256)
        if source_pts is not None:
            if not isinstance(source_pts,dict) or set(source_pts)!={'pts','timebase'} or type(source_pts['pts'])!=int or not isinstance(source_pts['timebase'],str):raise ValueError('bad original PTS contract')
            from fractions import Fraction
            if Fraction(source_pts['timebase'])<=0:raise ValueError('bad rational time base')
        h=frame_hash(rgb);key=(source_class,source_sha256,profile_sha256,grant_id,self.model_sha256,self.impl_sha256,h)
        if key in self._cache:
            self.hits+=1;raw=self._cache.pop(key);self._cache[key]=raw;rows=json.loads(raw);status='exact_scoped_cache_hit'
        else:
            self.misses+=1;rows=detect_hybrid(rgb,self._model,self._threshold);status='computed'
            raw=json.dumps(rows,separators=(',',':'),allow_nan=False).encode()
            if self.max_entries and len(raw)<=self.max_cache_bytes:
                while self._cache and (len(self._cache)>=self.max_entries or self.cache_bytes+len(raw)>self.max_cache_bytes):
                    _,old=self._cache.popitem(last=False);self.cache_bytes-=len(old);self.evictions+=1
                if self.cache_bytes+len(raw)<=self.max_cache_bytes:
                    self._cache[key]=raw;self.cache_bytes+=len(raw)
        auth()
        # Source-specific time is attached after cache retrieval, never stored in cached rows.
        return dict(status='candidate_only',cache_status=status,source_sha256=source_sha256,source_class=source_class,profile_sha256=profile_sha256,source_pts=source_pts,frame_rgb_sha256=h,model_sha256=self.model_sha256,implementation_sha256=self.impl_sha256,grant_id=grant_id,candidate_list_complete=False,candidate_only=True,confirmed_gameplay=False,retrospective_only=True,training_or_publication_authorized=False,candidates=rows)
