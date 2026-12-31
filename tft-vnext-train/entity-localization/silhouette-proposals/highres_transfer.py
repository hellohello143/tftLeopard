"""Exact 1280→640 geometry only, same frozen silhouette/ridge candidate logic."""
import hashlib,io
from PIL import Image
from combine import candidates
def run(data,arm='mixed24',scene='unknown'):
 with Image.open(io.BytesIO(data)) as im:
    w,h=im.size;rr=[]
    if (w,h)==(1280,720) and scene=='board_verified':
        rgb=im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)
        rr=candidates(rgb,arm,scene)
        for r in rr:r['bbox_xyxy_px']=[2*v for v in r['bbox_xyxy_px']]
 return dict(source_sha256=hashlib.sha256(data).hexdigest(),frame_size=[w,h],coordinates='source_pixel_xyxy_half_open',scene_argument=scene,arm=arm,candidates=rr,canonical_state=None,state_write=False,geometry_scope='exact_raster_halfscale_not_verified_game_viewport')
