"""Source-bound multilingual text CANDIDATES; no automatic observation admission."""
from __future__ import annotations
import argparse,hashlib,io,json,re,sys,unicodedata
from pathlib import Path
from PIL import Image,ImageOps
P=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(P/'visual-overlay-review-cli'))
from review import run as geometry
def locale_hint(raw):
    # Caller declaration only. BCP47-style shape validation, no inference/canonical aliasing.
    if raw=='und':return raw
    if not re.fullmatch(r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8}){0,4}',raw):raise ValueError('locale must be a BCP47-style hint or und')
    return raw
def norm(s):
    s=unicodedata.normalize("NFC",s.strip())
    # Preserve accents, case, punctuation, leading zeros and locale separators.
    return ' '.join(s.split())
def recognize(crop,reader):
    if reader is None:return None,'ocr_not_enabled',None
    if crop.width<5 or crop.height<4:return None,'raster_too_small',None
    views=[crop,ImageOps.expand(ImageOps.autocontrast(ImageOps.grayscale(crop)),2,fill=0).convert('RGB')]
    vals=[reader.read(v) for v in views];x,y=[norm(s) for s,p in vals];scores=[float(p) for s,p in vals]
    if not all(0<=p<=1 for p in scores):return None,'invalid_score',None
    if not x or x!=y or min(scores)<.92:return None,'view_disagreement_or_below_threshold',min(scores)
    return x,'unverified_two_view_literal_candidate',min(scores)
def boxes(review):
    groups=review['groups']
    for group,items in groups.items():
        for q in items:
            key=q['candidate_key']
            if q.get('name_strip_candidate'):yield key,'choice_title_region',q['name_strip_candidate']
            if q.get('title_bbox_candidate'):yield key,'generic_panel_title_region',q['title_bbox_candidate']
            if q.get('footer_text_region'):yield key,'generic_panel_footer_text_region',q['footer_text_region']
            if q.get('number_bbox_candidate'):yield key,'damage_row_printed_number_region',q['number_bbox_candidate']
            for part in ('header','footer'):
                z=q.get('adaptive_text_geometry',{}).get(part)
                if z and z.get('single_line_bbox_candidate'):yield key,'adaptive_'+part+'_literal_region',z['single_line_bbox_candidate']
def run(data,review,locale='und',reader=None,cap=32):
    if not 0<=cap<=64:raise ValueError('cap must be in [0,64]')
    locale=locale_hint(locale);digest=hashlib.sha256(data).hexdigest()
    if review.get('source_sha256')!=digest or review.get('state_write') is not False or review.get('canonical_state') is not None:raise ValueError('review-source mismatch or unauthorized state claim')
    out=[];seen=set()
    with Image.open(io.BytesIO(data)) as im:
        rgb=im.convert('RGB');w,h=rgb.size
        if review.get('frame_size')!=[w,h] or review.get('coordinates')!='source_pixel_xyxy_half_open':raise ValueError('review-frame geometry mismatch')
        for key,role,b in boxes(review):
            if len(b)!=4 or not all(isinstance(z,int) for z in b):continue
            l,t,r,bt=b
            if not(0<=l<r<=w and 0<=t<bt<=h):continue
            tag=(key,role,tuple(b))
            if tag in seen:continue
            seen.add(tag)
            if len(out)>=cap:break
            crop=rgb.crop(b);crop_sha=hashlib.sha256(crop.tobytes()).hexdigest()
            literal,reason,score=recognize(crop,reader)
            ident=hashlib.sha256(json.dumps([digest,key,role,b,crop_sha],separators=(',',':')).encode()).hexdigest()
            out.append(dict(evidence_id=ident,source_sha256=digest,frame_size=[w,h],source_candidate_key=key,coordinates='source_pixel_xyxy_half_open',bbox_xyxy_px=b,crop_rgb_sha256=crop_sha,locale_hint=locale,locale_evidence='caller_supplied_unverified' if locale!='und' else 'unknown',region_role=role,literal_candidate=literal,roi_sha256=crop_sha,hash_basis='raw_rgb',field_id='hud.text_raw',evidence_origin='machine_prediction',status='unknown',value=None,candidate=literal,temporal_scope='still_only',capture_patch=None,reason=reason,rank_score=round(score,6) if score is not None else None,score_semantics='uncalibrated_correlated_preprocessing_views',admission='unreviewed_machine_candidate',canonical_id=None,owner=None,world_target=None,numeric_value=None,state_write=False))
    return out
def cli():
 p=argparse.ArgumentParser();p.add_argument('frame',type=Path);p.add_argument('--scene',choices=['unknown','augment_choice','item_tooltip','trait_tooltip','generic_overlay','armory','damage_panel'],default='unknown');p.add_argument('--locale',default='und');p.add_argument('--ocr',action='store_true');p.add_argument('--cap',type=int,default=32);a=p.parse_args();data=a.frame.read_bytes();r=geometry(data,a.scene);reader=None
 if a.ocr:
    sys.path.insert(0,str(P.parent/'pretrained-ocr'));from probe import Reader;reader=Reader()
 for row in run(data,r,a.locale,reader,a.cap):print(json.dumps(row,ensure_ascii=False,allow_nan=False))
if __name__=='__main__':cli()
