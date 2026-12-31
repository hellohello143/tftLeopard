"""Exact original-source coordinates for a caller-verified damage-panel viewport.
Geometry logic delegates unchanged to earlier frozen damage.locate at 640x360.
Never assigns identity, ownership, current total damage, or confirmed game state."""
import argparse,hashlib,io,json,sys
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(P/'damage-trait-evidence'))
from damage import locate,read_number
def rect(b,w,h):
    if len(b)!=4 or any(isinstance(v,bool) or not isinstance(v,int) for v in b):raise ValueError('integer half-open source rectangle required')
    l,t,r,z=b
    if not 0<=l<r<=w or not 0<=t<z<=h:raise ValueError('rectangle outside source raster')
    return list(b)
def overlap(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def run(data,scene='unknown',viewport=None,occlusions=(),reader=None):
    d=hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as im:
        rgb=im.convert('RGB');w,h=rgb.size;mask=[rect(b,w,h) for b in occlusions]
        out=[];withheld=[];q=dict(version='verified-viewport-damage/0.1',source_sha256=d,frame_size=[w,h],coordinates='source_pixel_xyxy_half_open',caller_scene_hint=scene,caller_viewport=viewport,scene_verified_by_detector=False,source_occlusions=mask,source_occlusion_evidence='caller_supplied_unverified',candidates=out,withheld_candidate_regions=withheld,canonical_state=None,state_write=False)
        if scene!='damage_panel_visible' or viewport is None:q['reason']='unverified_scene_or_viewport';return q
        l,t,r,b=rect(viewport,w,h);vw,vh=r-l,b-t
        if vw%640 or vh%360 or vw//640!=vh//360 or not 1<=vw//640<=4:q['reason']='unsupported_exact_viewport';return q
        s=vw//640;q['viewport_scale']=s;q['reason']='geometry_only'
        v=rgb.crop((l,t,r,b));v=v.resize((640,360),Image.Resampling.BILINEAR) if s!=1 else v
        rr=locate(v)
        for i,a in enumerate(rr):
            keys=['row_bbox_xyxy','number_bbox_candidate','bar_color_bbox','portrait_bbox_candidate']
            bbs={k:[l+s*a[k][0],t+s*a[k][1],l+s*a[k][2],t+s*a[k][3]] for k in keys}
            row=dict(row_index=i,source_candidate_key=d+':damage-row:'+str(i),**bbs,canonical_unit_id=None,numeric_damage=None,owner=None,status='unreviewed_machine_candidate',candidate_numeric_literal=None,score_semantics='unverified_literal_candidate_not_damage_fact',state_write=False)
            if any(overlap(bbs['row_bbox_xyxy'],m)>0 for m in mask):
                row['status']='withheld_known_occlusion';withheld.append(row);continue
            bb=bbs['number_bbox_candidate'];row['number_roi_sha256']=hashlib.sha256(rgb.crop(bb).tobytes()).hexdigest();row['hash_basis']='raw_rgb'
            if reader is not None:row['candidate_numeric_literal']=read_number(rgb,bb,reader)
            out.append(row)
        return q
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('frame',type=Path);p.add_argument('--scene',choices=['unknown','damage_panel_visible'],default='unknown');p.add_argument('--viewport',nargs=4,type=int);p.add_argument('--occlusion',nargs=4,type=int,action='append',default=[]);p.add_argument('--ocr',action='store_true');a=p.parse_args();reader=None
 if a.ocr:
    sys.path.insert(0,str(P.parent/'pretrained-ocr'));from probe import Reader;reader=Reader()
 print(json.dumps(run(a.frame.read_bytes(),a.scene,a.viewport,a.occlusion,reader),allow_nan=False))
