"""Read one permitted local frame into a strictly non-authoritative review document.
No network or model loading. Scene supplied explicitly by a caller with independent evidence."""
import argparse,hashlib,importlib.util,io,json
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent.parent
def source(name,fn):
    spec=importlib.util.spec_from_file_location('overlay_review_'+name,P/fn)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def run(data,scene='unknown'):
    digest=hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as im:
        w,h=im.size;groups={};ver=[]
        if scene=='augment_choice':
            m=source('choice','augment-tooltip-geometry/choices_v2.py');groups['card_candidates']=m.locate(im);ver.append('symmetric_choice_geometry')
        elif scene in ('item_tooltip','trait_tooltip','generic_overlay','armory'):
            m=source('tooltip','damage-trait-evidence/tooltips.py');head=source('header','tooltip-header-adaptive/header.py')
            ps=m.locate(im)
            for r in ps:r['adaptive_text_geometry']=head.region(im,r['panel_bbox_xyxy'])
            groups['overlay_candidates']=ps;ver.extend(['generic_dark_rectangle','adaptive_icon_line'])
            if scene=='armory':groups['repeated_icon_candidates']=m.armory_icons(im);ver.append('repeated_icon_candidate')
        elif scene=='damage_panel':
            m=source('damage','damage-trait-evidence/damage.py');groups['damage_row_candidates']=m.locate(im);ver.append('spectral_damage_rows')
        elif scene!='unknown':raise ValueError('unsupported scene')
        for group,rows in groups.items():
            for i,r in enumerate(rows):
                r['candidate_key']=digest+':'+group+':'+str(i)
                r['status']='unreviewed_candidate'
        return dict(version='visual-overlay-review/0.1',source_sha256=digest,frame_size=[w,h],coordinates='source_pixel_xyxy_half_open',caller_scene_hint=scene,scene_verified=False,geometry_methods=ver,groups=groups,canonical_state=None,state_write=False,scope='Local geometric candidates only. Caller scene is not automatically verified; no identity, equipped-holder, numeric value, rank, trait activation, outcome or scene state is established.')
def cli():
 p=argparse.ArgumentParser();p.add_argument('frame',type=Path);p.add_argument('--scene',default='unknown',choices=['unknown','augment_choice','item_tooltip','trait_tooltip','generic_overlay','armory','damage_panel']);a=p.parse_args();print(json.dumps(run(a.frame.read_bytes(),a.scene),allow_nan=False))
if __name__=='__main__':cli()
