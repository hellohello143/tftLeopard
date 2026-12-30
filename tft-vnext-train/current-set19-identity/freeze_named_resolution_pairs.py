"""Freeze doubled source-native regions after visual correspondence review."""
import json,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parent;A=R.parent/'modern-global-acquisition/private';F=A/'luna-twitch-named-upgrades'
def sha(b):return hashlib.sha256(b).hexdigest()
j=json.loads((A/'luna-twitch-janelle/PRIVATE-adjudicated-janelle-panel-bodies.json').read_text())['rows'];k=json.loads((A/'luna-twitch-kurumx/PRIVATE-consensus-selected-body-frozen.json').read_text());old={a['source_sha256']:a for a in j+[k]}
rows=[]
for s in json.loads((F/'source-only-manifest.json').read_text()):
 p=A/s['same_underlying_source_preview_as'];q=F/s['source_file'];assert sha(p.read_bytes())==s['paired_640_sha256'] and sha(q.read_bytes())==s['source_sha256']
 lo=Image.open(p).convert('RGB');hi=Image.open(q).convert('RGB');assert lo.size==(640,360) and hi.size==(1280,720)
 a=old[s['paired_640_sha256']];bb=a['body_bbox_xyxy_px'];hb=[2*v for v in bb];lc=lo.crop(bb);hc=hi.crop(hb)
 assert sha(lc.tobytes())==a.get('body_crop_rgb_sha256',a.get('root_roi_rgb_sha256'))
 x=np.asarray(lc,dtype=np.float32);y=np.asarray(hc.resize(lc.size,Image.Resampling.LANCZOS),dtype=np.float32)
 corr=float(np.corrcoef(x.ravel(),y.ravel())[0,1]);assert corr>.90
 rows.append({'low_file':s['same_underlying_source_preview_as'],'high_file':s['source_file'],'low_sha':s['paired_640_sha256'],'high_sha':s['source_sha256'],'printed_name':a['printed_name'],'low_roi':bb,'high_roi':hb,'low_crop_hash':sha(lc.tobytes()),'high_crop_hash':sha(hc.tobytes()),'downscale_crop_pearson_corr':corr})
with (R/'private/named-resolution-pairs-frozen.json').open('x') as f:json.dump({'scope':'Same source VOD page explicitly linked 1280 preview and 640 thumbnail. High crop exactly doubled prior reviewed native box; top-left correspondence visually verified before rank, high-to-low downsample correlation for geometric check only. No enlarged 640 source used for new inference. Paired repeated sources; actual game capture dimensions/patch/PTS unverified. Two Janelle card-linked diagnostics and one Kurumx direct selection review. No selection from new prediction.', 'rows':rows},f,indent=2)
