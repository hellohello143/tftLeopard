"""Research-only pinned official PP-OCRv5 mobile ONNX reader; no install or API."""
from pathlib import Path
import hashlib, math
from PIL import Image
import numpy as np
import yaml

REV='ed152b8b495f84de93cda5709d768548a9127622'
MANIFEST={
 'inference.onnx':(16534782,'da72dc72ca4dc220df0dfde68c1dedc31c58d3e76a25871122e5056227d50092'),
 'inference.yml': (148345,'5dfeb2777f6d0db8177d8128a8acfcf6e6276dc4ac73ea3bf0dc06d6a5e85d8e')
}
def verified(directory,name):
    p=Path(directory)/name;n,h=MANIFEST[name]
    if p.stat().st_size!=n or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError(f'model asset does not match pinned {name}')
    return p
def vocab(directory):
    cfg=yaml.safe_load(verified(directory,'inference.yml').read_text())
    if cfg['Global']['model_name']!='PP-OCRv5_mobile_rec' or cfg['PostProcess']['name']!='CTCLabelDecode':raise ValueError('unexpected official config')
    assert cfg['PreProcess']['transform_ops'][0]['DecodeImage']['img_mode']=='BGR'
    assert cfg['PreProcess']['transform_ops'][2]['RecResizeImg']['image_shape']==[3,48,320]
    chars=cfg['PostProcess']['character_dict']
    if len(chars)!=18383 or len(set(chars))!=18383 or any(not isinstance(x,str) for x in chars):raise ValueError('dictionary structure mismatch')
    return ['']+chars+[' ']

class FixedPad:
    """Documented base shape with project PIL resampler; narrow oracle crops only."""
    def __init__(self,s,v):self.s=s;self.vocab=v
    def read(self,im):
        im=im.convert('RGB');used=min(320,max(1,math.ceil(48*im.width/im.height)))
        a=np.asarray(im.resize((used,48),Image.Resampling.BILINEAR),dtype=np.float32)[:,:,::-1]
        x=np.zeros((1,3,48,320),dtype=np.float32);x[0,:,:,:used]=a.transpose(2,0,1)/127.5-1
        o=self.s.run(None,{'x':x})[0][0]
        if o.shape[-1]!=len(self.vocab) or not np.all(np.isfinite(o)):raise ValueError('unexpected OCR output')
        # Official graph produces normalized CTC posteriors; do not silently reinterpret wrong graph.
        if np.min(o)<0 or not np.allclose(o.sum(-1),1,atol=1e-3):raise ValueError('unexpected non-probability output')
        idx=o.argmax(-1);pr=o[np.arange(len(idx)),idx];keep=(idx!=0)&np.r_[True,idx[1:]!=idx[:-1]]
        return ''.join(self.vocab[i] for i in idx[keep]),float(pr[keep].mean()) if keep.any() else 0.
def load(directory,ort):
    p=verified(directory,'inference.onnx');v=vocab(directory)
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1;opts.log_severity_level=3
    s=ort.InferenceSession(str(p),sess_options=opts,providers=['CPUExecutionProvider'])
    inputs=s.get_inputs();outputs=s.get_outputs()
    if len(inputs)!=1 or inputs[0].name!='x' or inputs[0].shape[1:3]!=[3,48] or len(outputs)!=1 or outputs[0].shape[-1]!=len(v):raise ValueError('unexpected ONNX model signature')
    return FixedPad(s,v)
