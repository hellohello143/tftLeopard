"""Exact-width-only research batch. No padding-policy change."""
from pathlib import Path
import sys,math,collections
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from compact_pp_worker import CompactPPReader
class BatchReader:
    def __init__(self,reader,max_batch=8):
        if type(max_batch) is not int or not 1<=max_batch<=8:raise ValueError('batch limit')
        self.s=reader.s;self.vocab=reader.vocab;self.max_batch=max_batch
    def tensor(self,im):
        im=im.convert('RGB');used=min(320,max(1,math.ceil(48*im.width/im.height)));w=CompactPPReader.tensor_width(used)
        a=np.asarray(im.resize((used,48),Image.Resampling.BILINEAR),dtype=np.float32)[:,:,::-1]
        x=np.zeros((3,48,w),dtype=np.float32);x[:,:,:used]=a.transpose(2,0,1)/127.5-1
        return x
    def decode(self,o):
        if o.ndim!=2 or o.shape[-1]!=len(self.vocab):raise ValueError('unexpected vocabulary/output shape')
        if np.min(o)<0 or not np.allclose(o.sum(axis=-1),1,atol=1e-3):
            p=o-o.max(axis=-1,keepdims=True);p=np.exp(p);o=p/p.sum(axis=-1,keepdims=True)
        idx=o.argmax(-1);p=o[np.arange(len(idx)),idx];keep=(idx!=0)&np.r_[True,idx[1:]!=idx[:-1]]
        return ''.join(self.vocab[i] for i in idx[keep]),float(np.mean(p[keep])) if keep.any() else 0.
    def logits_many(self,images):
        groups=collections.defaultdict(list);ts=[self.tensor(im) for im in images]
        for i,t in enumerate(ts):groups[t.shape].append(i)
        out=[None]*len(ts)
        for shape,ids in groups.items():
            for start in range(0,len(ids),self.max_batch):
                block=ids[start:start+self.max_batch];x=np.stack([ts[i] for i in block],axis=0)
                o=self.s.run(None,{'x':x})[0]
                if o.ndim!=3 or o.shape[0]!=len(block) or o.shape[-1]!=len(self.vocab):raise ValueError('batch output shape mismatch')
                for j,i in enumerate(block):out[i]=o[j]
        return out
    def read_many(self,images):
        return [self.decode(o) for o in self.logits_many(images)]
