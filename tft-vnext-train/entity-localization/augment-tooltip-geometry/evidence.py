"""Geometry + optional local text readback; canonical identity and game state never assigned."""
from __future__ import annotations
import hashlib,io,json,argparse,sys
from pathlib import Path
from PIL import Image,ImageOps
import numpy as np
from choices import locate as choices
from hover import locate as panels
def crop_read(im,box,reader):
    a=im.crop(tuple(box));ar=np.asarray(a.convert('RGB'));gray=np.min(ar,axis=2)
    # A single likely title line is brighter than background. Split along blank rows.
    p=(gray>135).mean(1);active=p>.035
    d=np.diff(np.r_[False,active,False].astype(np.int8));runs=[(int(y),int(z)) for y,z in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)) if z-y>=2]
    if runs:
        y,z=max(runs,key=lambda r:float(p[r[0]:r[1]].sum())*(1.0 if (r[0]+r[1])/2<a.height*.78 else .45));a=a.crop((0,max(0,y-3),a.width,min(a.height,z+3)))
    if reader is None:return dict(text_candidate=None,status='geometry_only')
    vals=[]
    views=[a,ImageOps.expand(ImageOps.autocontrast(ImageOps.grayscale(a)),3,fill=8).convert('RGB')]
    for v in views:
        t,s=reader.read(v);t=t.strip();vals.append((t,float(s)))
    good=[t for t,s in vals if len(t)>=3 and s>=.87]
    text=good[0] if len(good)==2 and good[0].casefold()==good[1].casefold() else None
    return dict(text_candidate=text,status='two_view_candidate' if text else 'abstained',rank_scores=[round(s,3) for t,s in vals])
def locate(im,reader=None):
    cs=choices(im)
    if cs:
        for r in cs:r['printed_name_evidence']=crop_read(im,r['name_strip_candidate'],reader)
        return dict(scene_hint='three_card_augment_choice_candidate',choice_cards=cs,overlays=[],state_write=False)
    ps=panels(im)
    for p in ps:
        h=p['header_candidate'];p['header_text_evidence']=crop_read(im,h,reader);l,t,r,b=p['bbox_xyxy']; bw=r-l;bh=b-t
        # Candidate left-side selected-augment list with repeated icon+text row structure.
        p['selected_list_rows_candidate']=[]
        if .55<bw/bh<1.2:
            p['selected_list_rows_candidate']=[dict(icon_bbox_candidate=[round(l+.06*bw),round(t+(.21+.26*i)*bh),round(l+.32*bw),round(t+(.42+.26*i)*bh)],text_bbox_candidate=[round(l+.34*bw),round(t+(.25+.26*i)*bh),round(r-.03*bw),round(t+(.38+.26*i)*bh)]) for i in range(3)]
            for q in p['selected_list_rows_candidate']:q['printed_name_evidence']=crop_read(im,q['text_bbox_candidate'],reader)
        else:
            p['tooltip_title_candidate']=[round(l+.24*bw),t+2,r-4,round(t+min(.36*bh,.25*bw))]
            p['tooltip_title_evidence']=crop_read(im,p['tooltip_title_candidate'],reader)
    return dict(scene_hint='text_overlay_candidates' if ps else 'unknown',choice_cards=[],overlays=ps,state_write=False)
def run(path,reader=None):
    raw=path.read_bytes();dig=hashlib.sha256(raw).hexdigest()
    with Image.open(io.BytesIO(raw)) as im:
        return dict(source_sha256=dig,frame_size=list(im.size),coordinates='source_xyxy_half_open',**locate(im,reader))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('frame',type=Path);a.add_argument('--ocr',action='store_true',help='Use locally installed pinned PP-OCR adapter');x=a.parse_args();reader=None
    if x.ocr:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'pretrained-ocr'))
        from probe import Reader
        reader=Reader()
    print(json.dumps(run(x.frame,reader),ensure_ascii=False,allow_nan=False))
