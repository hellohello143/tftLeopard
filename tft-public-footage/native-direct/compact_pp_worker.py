"""Research-only dynamic-width OCR for a DEDICATED one-policy worker.

Same pinned ONNX weights and full resized token; reduce unused *right padding*.
Shape can change numerical outputs. Do not silently enable on an existing
shared inference service. Explicit startup only, before running predictions.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image
import native_direct_predictor as native
import predictor_v2 as p2
import stage_crosscheck_predictor as conservative
class CompactPPReader:
    def __init__(self,reader):
        self.s=reader.s;self.vocab=reader.vocab
    @staticmethod
    def tensor_width(used):
        if not 1<=used<=320:raise ValueError('unexpected normalized token width')
        # Retain at least 32px right context except at the existing 320 cap.
        return min(320,max(128,int(math.ceil((used+32)/32))*32))
    def read(self,im):
        im=im.convert('RGB');used=min(320,max(1,math.ceil(48*im.width/im.height)));w=self.tensor_width(used)
        a=np.asarray(im.resize((used,48),Image.Resampling.BILINEAR),dtype=np.float32)[:,:,::-1]
        x=np.zeros((1,3,48,w),dtype=np.float32);x[0,:,:,:used]=a.transpose((2,0,1))/127.5-1
        o=self.s.run(None,{'x':x})[0][0]
        if o.shape[-1]!=len(self.vocab): raise ValueError('pinned vocabulary mismatch')
        if np.min(o)<0 or not np.allclose(o.sum(axis=-1),1,atol=1e-3):
            logits=o-o.max(axis=-1,keepdims=True);o=np.exp(logits);o/=o.sum(axis=-1,keepdims=True)
        idx=o.argmax(-1);p=o[np.arange(len(idx)),idx];keep=(idx!=0)&np.r_[True,idx[1:]!=idx[:-1]]
        return ''.join(self.vocab[i] for i in idx[keep]),float(np.mean(p[keep])) if keep.any() else 0.
def configure_dedicated_worker():
    """One-time explicit configuration. Never swap a reader during concurrent calls."""
    current=p2.pp_reader()
    if isinstance(current,CompactPPReader):raise RuntimeError('compact worker already configured')
    reader=CompactPPReader(current)
    p2.pp_reader=lambda:reader
    return conservative.predict
