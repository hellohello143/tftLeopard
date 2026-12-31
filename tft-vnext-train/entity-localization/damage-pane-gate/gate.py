"""Structural pane review gate. Even a positive gate is a candidate not a verified game state."""
from __future__ import annotations
import hashlib,io,json,sys,unicodedata
from pathlib import Path
from PIL import Image,ImageOps
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'damage-row-repeat'))
from repeat_rows import locate
from features import features
def norm(s):return unicodedata.normalize('NFC',' '.join(s.strip().split())).casefold()
def run(data,viewport=None,reader=None,expected_title_literals=()):
    digest=hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as im:
        w,h=im.size;out=dict(source_sha256=digest,frame_size=[w,h],source_viewport=viewport,pane_visual_candidate=False,scene_verified=False,rows=[],withheld_row_count=0,state_write=False,canonical_state=None,title_literal_corroborated=False,candidate_title_literal=None)
        if viewport is None:out['reason']='viewport_unverified';return out
        rows=locate(im,scene='damage_panel_visible',viewport=viewport)
        f=features(im,rows,viewport);out['withheld_row_count']=len(rows)
        if f is None:out['reason']='insufficient_repeat_evidence';return out
        out['structural_evidence']={k:v for k,v in f.items() if not k.startswith('normalized')}
        # Conservative gate fixed after old dev. It cannot confirm actual damage or a portrait class.
        yes=(f['gutter_score']>=.82 and f['gutter_dark']>=.90 and f['gutter_stable']>=.80 and f['title_matte']>=.74 and f['title_line_opportunities']>=1)
        if not yes:out['reason']='matte_pane_signature_not_supported';return out
        out['pane_visual_candidate']=True;out['rows']=rows;out['withheld_row_count']=0;out['reason']='unverified_pane_geometry_candidate'
        if reader is not None and expected_title_literals:
            l,t,r,b=viewport;s=(r-l)/1280
            allowed={norm(a) for a in expected_title_literals if norm(a)}
            for bb in f['normalized_line_boxes']:
                q=[round(l+int(bb[0])*s),round(t+int(bb[1])*s),round(l+int(bb[2])*s),round(t+int(bb[3])*s)]
                if q[2]<=q[0] or q[3]<=q[1]:continue
                c=im.crop(q);a=reader.read(c);b0=reader.read(ImageOps.autocontrast(ImageOps.grayscale(c)).convert('RGB'))
                if min(a[1],b0[1])>=.90 and norm(a[0])==norm(b0[0]) and norm(a[0]) in allowed:
                    out['title_literal_corroborated']=True;out['candidate_title_literal']=a[0].strip();break
        return out
