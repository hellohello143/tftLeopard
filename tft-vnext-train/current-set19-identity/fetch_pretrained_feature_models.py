"""Fetch explicit Apache-2.0 ONNX feature extractors by pinned SHA-256.
Model files are kept locally; no external inference, no game-art weights bundled."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'private/pretrained';ROOT.mkdir(parents=True,exist_ok=True)
SPECS={
 'dino':{'repo':'ipsilondev/dinov2-small-onnx','revision':'b5c7415ae507fcb621de3efac37c6ffa24eaa9e5','file':'model_quantized.onnx','bytes':25127916,'sha256':'43d7519c3706c5453f1e616923f34f5b7ecba2f97eb2111d7d0bac73b276f333','license':'Apache-2.0','base_model':'facebook/dinov2-small','base_source':'https://github.com/facebookresearch/dinov2'},
 'mobilenet':{'repo':'t9749/mobilenetv3-small-features-onnx','revision':'044b5f56cbeaad1be711b9b49d8dc6e62ca6a1d6','file':'mnv3s_feat_fp16.onnx','bytes':3064598,'sha256':'6808afe3c911792569f84cd40e958ab2d2e4f2c87cbd0bbefd0315a410c2ea8e','license':'Apache-2.0','base_model':'timm/mobilenetv3_small_100.lamb_in1k','base_revision':'76b303ec28c466e9df37f4745dfb7aef20ab87ae'},
}
p=argparse.ArgumentParser();p.add_argument('--model',choices=['dino','mobilenet','both'],default='both');args=p.parse_args()
for k,s in SPECS.items():
    if args.model not in (k,'both'):continue
    u=f"https://huggingface.co/{s['repo']}/resolve/{s['revision']}/{s['file']}"
    f=ROOT/s['file']
    if f.exists():b=f.read_bytes()
    else:
        with urllib.request.urlopen(u,timeout=60) as r:b=r.read(s['bytes']+1)
    assert len(b)==s['bytes'] and hashlib.sha256(b).hexdigest()==s['sha256']
    if not f.exists():f.write_bytes(b)
    mf=ROOT/('manifest.json' if k=='dino' else 'mobilenet-manifest.json')
    if not mf.exists():mf.write_text(json.dumps(s|{'source_url':u,'model_card':'https://huggingface.co/'+s['repo'],'scope':'Pinned public pretrained visual features, no derived game references published.'},indent=2)+'\n')
    print(k,len(b),s['sha256'])
