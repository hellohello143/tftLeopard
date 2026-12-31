"""Frozen matched source anchor profile descriptors, metadata checks."""
import hashlib,json
PROFILES={
 'original':(((32,64,128,256,512),)*3,((.5,1.,2.),)*3),
 'compact_level_half_octave':(((16,23,32),(32,45,64),(64,91,128)),((.5,1.,2.),)*3),
}
def descriptor(name):
    if name not in PROFILES:raise ValueError('unknown frozen anchor profile')
    sizes,ratios=PROFILES[name]
    n={len(s)*len(r) for s,r in zip(sizes,ratios)}
    if len(n)!=1:raise ValueError('incompatible shared head')
    n=n.pop()
    return dict(name=name,sizes=[list(x) for x in sizes],ratios=[list(x) for x in ratios],anchors_per_location=n,feature_channels=256,anchor_head_shape={'rpn.head.cls_logits.weight':[n,256,1,1],'rpn.head.cls_logits.bias':[n],'rpn.head.bbox_pred.weight':[4*n,256,1,1],'rpn.head.bbox_pred.bias':[4*n]})
def profile_sha(d):return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def verify_model_metadata(meta):
    if meta.get('version')!='tft-body-supervised-anchor-ablation/1.0' or meta.get('architecture')!='torchvision_fasterrcnn_mobilenet_v3_large_fpn_anchor_ablation':raise ValueError('detector metadata incompatible')
    cfg=meta.get('config')
    if not isinstance(cfg,dict) or 'anchor_profile' not in cfg:raise ValueError('missing pinned anchor profile')
    d=descriptor(cfg['anchor_profile'])
    if meta.get('anchor_profile')!=d or meta.get('anchor_profile_sha256')!=profile_sha(d):raise ValueError('anchor profile metadata mismatch')
    if meta.get('initialization')!='random_no_download' or meta.get('initialization_sha256') is not None or meta.get('initialization_license_reference') is not None:raise ValueError('anchor ablation requires new random initialization')
    return d
def verify_state_shapes(state,d):
    for k,s in d['anchor_head_shape'].items():
        if k not in state or list(state[k].shape)!=s:raise ValueError('anchor-profile checkpoint head shape mismatch')
