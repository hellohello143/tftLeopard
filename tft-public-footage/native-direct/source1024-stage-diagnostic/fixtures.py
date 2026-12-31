"""Artificial plates from unchanged source-free native720 geometry tests."""
from PIL import Image,ImageDraw,ImageFont
import hashlib
from pathlib import Path
import route1024 as r
def h(x):return hashlib.sha256(str(x).encode()).hexdigest()
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def plate(token='3-2',style='visible',offset=(0,0)):
    im=Image.new('RGB',(1280,720),(100,105,115));d=ImageDraw.Draw(im)
    if style!='fake_world':
        d.rectangle((495,0,785,28),fill=(20,48,52));d.rectangle((495,25,785,27),fill=(95,76,44))
    d.rectangle((495,29,784,33),fill=(5,7,9));d.rectangle((640,30,783,32),fill=(72,181,190))
    if style!='hidden':
        f=ImageFont.truetype(FONT,17)
        d.text((505,1),token,font=f,fill=(225,228,218))
    view=im.resize((1024,576),Image.Resampling.LANCZOS)
    x,y=offset
    if x or y:
        outer=Image.new('RGB',(1024+x+20,576+y+20),(12,13,14));outer.paste(view,(x,y));return outer,[x,y,x+1024,y+576]
    return view,[0,0,1024,576]
def receipt(im,b):
    return dict(schema=r.SCHEMA,source_scope='generated_fixture_only',source_kind='generated_fixture',source_use_authorized=True,complete_viewport_independently_reviewed=True,layout_compatible_independently_reviewed=True,layout_scope='generated_fixture_only',reviewer_id='generated_fixture_truth',decoded_rgb_sha256=r.rgb_digest(im),asset_sha256=h('fixture_asset'),frame_sha256=h('fixture_frame'),viewport_measurement_evidence_sha256=h('generated_exact_bounds'),layout_review_evidence_sha256=h('generated_layout_geometry'),source_authorization_evidence_sha256=h('self_generated'),pts=0,time_base=[1,1],player_viewport_xyxy=b,route_code_sha256=hashlib.sha256(Path(r.__file__).read_bytes()).hexdigest(),reference_geometry_code_sha256=hashlib.sha256(Path(r.old.__file__).read_bytes()).hexdigest())
