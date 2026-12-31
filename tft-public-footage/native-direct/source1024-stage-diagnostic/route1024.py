"""Stage-only explicit source1024 geometry research route; no frame normalization."""
from __future__ import annotations
import time,math,hashlib,json,re,sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import label,find_objects
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
import native720_stage_track_fallback as old
from predictor import read_stage as fast_stage
F='phase.round_raw';CORE=(F,'lobby.level','economy.gold')
SCHEMA='leopard-source1024-stage-diagnostic/1';S=4/5;W,H=1024,576
def floor_scale(n):return int(math.floor(n*S+1e-9))
def ceil_scale(n):return int(math.ceil(n*S-1e-9))
def hashhex(x):return isinstance(x,str) and bool(re.fullmatch('[0-9a-f]{64}',x))
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def rgb_digest(im):return hashlib.sha256(f'RGB:{im.width}x{im.height}\0'.encode()+im.tobytes()).hexdigest()
def valid_box(b,w,h):
    return isinstance(b,list) and len(b)==4 and all(type(x) is int for x in b) and 0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h
def map_ref_box(b):
    """Conservative exact rational map canonical reference bounds within viewport."""
    if not valid_box(b,1280,720):raise ValueError('invalid canonical source box')
    return [b[0]*4//5,b[1]*4//5,(4*b[2]+4)//5,(4*b[3]+4)//5]
class View:
    """Local measured source viewport; only actual local crop requests touch pixels."""
    def __init__(self,im,box):
        if im.mode!='RGB' or not valid_box(box,im.width,im.height) or box[2]-box[0]!=W or box[3]-box[1]!=H:raise ValueError('exact complete 1024x576 player viewport required')
        self.im=im;self.box=box;self.width=W;self.height=H
    def absolute(self,b):
        if not valid_box(list(b),W,H):raise ValueError('crop must be inside measured player viewport')
        return [b[0]+self.box[0],b[1]+self.box[1],b[2]+self.box[0],b[3]+self.box[1]]
    def crop(self,b):return self.im.crop(self.absolute(b))
def gate(im,r,expected):
    try:
        if type(r) is not dict or not hashhex(expected) or digest(r)!=expected:return 'receipt_missing_or_pin_mismatch'
        if r.get('schema')!=SCHEMA:return 'receipt_schema_mismatch'
        if r.get('source_scope') not in ('generated_fixture_only','authorized_current_diagnostic'):return 'source_scope_unsupported'
        if r['source_scope']=='generated_fixture_only' and r.get('source_kind')!='generated_fixture':return 'fixture_scope_mismatch'
        if r['source_scope']=='authorized_current_diagnostic' and r.get('source_kind') not in ('authorized_local_diagnostic_recording','authorized_local_diagnostic_static_preview'):return 'source_kind_unsupported'
        if r.get('source_use_authorized') is not True or r.get('complete_viewport_independently_reviewed') is not True or r.get('layout_compatible_independently_reviewed') is not True:return 'missing_source_or_layout_review'
        if r['source_scope']=='authorized_current_diagnostic' and (r.get('layout_scope')!='current_set19_diagnostic_only' or r.get('source_claimed_set_id')!='19' or not hashhex(r.get('layout_gate_result_sha256'))):return 'current_layout_review_missing'
        if r.get('route_code_sha256')!=hashlib.sha256(P.joinpath('route1024.py').read_bytes()).hexdigest() or r.get('reference_geometry_code_sha256')!=hashlib.sha256(Path(old.__file__).read_bytes()).hexdigest():return 'route_or_reference_geometry_pin_mismatch'
        if not isinstance(r.get('reviewer_id'),str) or not r['reviewer_id'].strip():return 'reviewer_missing'
        for k in ('decoded_rgb_sha256','asset_sha256','frame_sha256','viewport_measurement_evidence_sha256','layout_review_evidence_sha256','source_authorization_evidence_sha256'):
            if not hashhex(r.get(k)):return 'missing_'+k
        if r['source_kind']=='authorized_local_diagnostic_static_preview':
            if type(r.get('static_ordinal')) is not int or r['static_ordinal']<0 or r.get('pts') is not None or r.get('time_base') is not None:return 'missing_exact_static_preview_ordinal'
        else:
            if type(r.get('pts')) is not int or not isinstance(r.get('time_base'),list) or len(r['time_base'])!=2 or not all(type(x) is int and x>0 for x in r['time_base']):return 'missing_frame_timestamp'
        View(im,r['player_viewport_xyxy'])
        if rgb_digest(im)!=r['decoded_rgb_sha256']:return 'decoded_source_digest_mismatch'
        return None
    except (ValueError,TypeError,KeyError,AttributeError):return 'invalid_source_receipt'
def segments(mask,gap):
    xs=np.flatnonzero(mask)
    if not len(xs):return []
    cuts=np.r_[0,np.flatnonzero(np.diff(xs)>gap)+1,len(xs)]
    return [(int(xs[a]),int(xs[b-1])+1) for a,b in zip(cuts[:-1],cuts[1:])]
def tracks(view):
    x0,y0,x1,y1=map_ref_box([285,0,1020,82]);a=np.asarray(view.crop((x0,y0,x1,y1)),np.int16);r,g,b=a.transpose(2,0,1)
    dark=a.max(2)<=36;cyan=(g>=100)&(b>=100)&(g-r>=32)&(b-r>=32)&(np.abs(g-b)<=45);mask=dark|cyan;h,w=mask.shape;rows=[]
    for y in range(h):
        for l,R in segments(mask[y],floor_scale(3)):
            if not ceil_scale(190)<=R-l<=floor_scale(490) or l<ceil_scale(5) or R>=w-ceil_scale(5):continue
            d=float(mask[y,l:R].mean())
            if d<.94:continue
            rows.append((y,l,R,float(cyan[y,l:R].mean())))
    groups=[]
    for v in rows:
        y,l,R,cy=v;m=next((q for q in groups if y-q[-1][0]<=max(1,ceil_scale(1)) and abs(l-q[-1][1])<=floor_scale(8) and abs(R-q[-1][2])<=floor_scale(8)),None)
        if m is None:groups.append([v])
        else:m.append(v)
    out=[]
    for q in groups:
        ys=[p[0] for p in q];ht=max(ys)-min(ys)+1
        if not ceil_scale(2)<=ht<=floor_scale(13):continue
        l=round(float(np.median([p[1] for p in q])));R=round(float(np.median([p[2] for p in q])));cy=max(p[3] for p in q);spread=max(p[1] for p in q)-min(p[1] for p in q)+max(p[2] for p in q)-min(p[2] for p in q)
        if spread>floor_scale(20) or (cy<.01 and ht<ceil_scale(4)):continue
        score=float(min(1.,ht/(5*S))*.40+min(1.,cy/.12)*.35+(1-min(1.,spread/(20*S)))*.25)
        bbox=[l+x0,min(ys)+y0,R+x0,max(ys)+y0+1]
        out.append({'bbox':bbox,'score':score,'cyan_fraction':cy,'edge_spread':spread})
    return sorted(out,key=lambda z:(-z['score'],z['bbox']))[:3]
def track_scale(b):return max(.72,min(1.35,(b[2]-b[0])/(290*S)))
def bounds(cx,cy,w,h):
    # lengths already expressed in actual source coordinates.
    b=[max(0,math.floor(cx-w/2)),max(0,math.floor(cy-h/2)),min(W,math.ceil(cx+w/2)),min(H,math.ceil(cy+h/2))]
    return b if valid_box(b,W,H) else None
def rail_context(view,t,layout):
    x,y,X,Y=t['bbox'];s=track_scale(t['bbox']);k=s*S
    if layout=='expanded':
        if y<ceil_scale(12):return {'eligible':False,'reason':'expanded_prior_plate_missing'}
        p=[x,max(0,math.floor(y-24*k)),X,max(1,math.ceil(y-5*k))]
        q=[x,max(0,y-ceil_scale(10)),X,max(1,y-ceil_scale(1))]
        if not valid_box(p,W,H) or not valid_box(q,W,H):return {'eligible':False,'reason':'invalid_plate_geometry'}
        a=np.asarray(view.crop(p),np.int16);e=np.asarray(view.crop(q),np.int16);r,g,b=a.transpose(2,0,1)
        teal=(a.mean(2)<77)&(g>=r+3)&(b>=r+3);red,green,blue=e.transpose(2,0,1);warm=(red>=green-3)&(green>=blue-3)&(red-blue>=12)&(e.mean(2)>=28)&(e.mean(2)<=160)
        dark=float((a.mean(2)<75).mean());tf=float(teal.mean());col=float((teal.mean(0)>.45).mean());trim=float(warm.mean(1).max())
        return {'eligible':dark>=.64 and tf>=.40 and col>=.45 and trim>=.65,'dark_plate_fraction':dark,'teal_fraction':tf,'teal_column_fraction':col,'warm_trim_fraction':trim}
    ends=[]
    for L,R in [(max(0,x-ceil_scale(40)),max(1,x-ceil_scale(2))),(min(W-1,X+ceil_scale(2)),min(W,X+ceil_scale(40)))]:
        p=[L,max(0,y-ceil_scale(4)),R,min(H,Y+ceil_scale(8))]
        if not valid_box(p,W,H):return {'eligible':False,'reason':'invalid_end_plate_geometry'}
        a=np.asarray(view.crop(p),np.int16);r,g,b=a.transpose(2,0,1);teal=(a.mean(2)<77)&(g>=r+3)&(b>=r+3);white=(a.mean(2)>135)&((a.max(2)-a.min(2))<70)
        ends.append({'dark_fraction':float((a.mean(2)<75).mean()),'teal_fraction':float(teal.mean()),'white_glyph_fraction':float(white.mean())})
    return {'eligible':all(e['dark_fraction']>=.35 and e['teal_fraction']>=.30 and .02<=e['white_glyph_fraction']<=.35 for e in ends),'end_plates':ends}
def candidates(view,hints,search):
    a,b,c,d=search;rgb=np.asarray(view.crop(search),np.float32)/255;g=rgb@np.array([.299,.587,.114],np.float32);sat=rgb.max(2)-rgb.min(2)
    lo=float(np.quantile(g,.10));hi=float(np.quantile(g,.97));masks=[g>=max(.40,lo+.52*(hi-lo)),g>=max(.52,lo+.66*(hi-lo)),(g>=max(.38,lo+.48*(hi-lo)))&(sat<.35)];boxes=set()
    for mask in masks:
        z,_=label(mask);cs=[]
        for ob in find_objects(z):
            if ob is None:continue
            y,x=ob;w=x.stop-x.start;h=y.stop-y.start
            if ceil_scale(2)<=w<=floor_scale(36) and ceil_scale(4)<=h<=floor_scale(23):cs.append((x.start,y.start,x.stop,y.stop))
        cs.sort();cs=cs[:100]
        for i,x in enumerate(cs):
            q=list(x);boxes.add(tuple(q))
            for j in range(i+1,min(i+7,len(cs))):
                z=cs[j];gap=z[0]-q[2];over=max(0,min(q[3],z[3])-max(q[1],z[1]))
                if gap>floor_scale(8):break
                if over<.22*min(q[3]-q[1],z[3]-z[1]):continue
                q=[min(q[0],z[0]),min(q[1],z[1]),max(q[2],z[2]),max(q[3],z[3])]
                if q[2]-q[0]<=floor_scale(65):boxes.add(tuple(q))
    p=ceil_scale(1);allb=set(tuple(h) for h in hints)
    for x,y,X,Y in boxes:allb.add((max(a,x+a-p),max(b,y+b-p),min(c,X+a+p),min(d,Y+b+p)))
    centers=[np.array([(h[0]+h[2])/2,(h[1]+h[3])/2]) for h in hints];scale=np.array([40*S,18*S])
    scores={}
    for B in allb:
        if not valid_box(list(B),W,H):continue
        x,y,X,Y=B;w=X-x;h=Y-y
        if not (ceil_scale(6)<=h<=floor_scale(25) and ceil_scale(13)<=w<=floor_scale(49)):continue
        center=np.array([(x+X)/2,(y+Y)/2]);dist=min(float(np.linalg.norm((center-v)/scale)) for v in centers)
        q=np.asarray(view.crop(B).convert('L'),np.float32)/255;contrast=float(np.quantile(q,.95)-np.quantile(q,.1));scores[B]=contrast-dist*.16-abs(h/S-14)/17*.12
    out=[]
    for B in sorted(scores,key=lambda b:(-scores[b],b)):
        if scores[B]<-.2:continue
        if any(old.base.overlap(B,z['roi'])>.6 for z in out):continue
        out.append({'roi':list(B),'geometry_score':scores[B]})
        if len(out)>=3:break
    return out
def proposals(view,tt=None):
    out=[]
    for t in tracks(view) if tt is None else tt:
        if t['score']<.62:continue
        x,y,X,Y=t['bbox'];k=S*track_scale(t['bbox'])
        for layout,cx,cy in [('expanded',x+28*k,y-17*k),('collapsed',x-20*k,y+5*k)]:
            if cy<ceil_scale(2):continue
            context=rail_context(view,t,layout)
            if not context['eligible']:continue
            search=bounds(cx,cy,62*k,38*k)
            hints=[bounds(cx+dx*k,cy+dy*k,w*k,h*k) for dx,dy,w,h in [(0,0,24,14),(-5,0,24,14),(5,0,24,14),(0,-4,24,14),(0,4,28,16)]]
            hints=[h for h in hints if h is not None]
            if not search or not hints or search[2]-search[0]<ceil_scale(20) or search[3]-search[1]<ceil_scale(8):continue
            for q in candidates(view,hints,search):
                b=q['roi'];crop=view.crop(b);e=old.shared.stage_location_evidence(crop)
                if not e['eligible'] or not old.stage_context(view,b):continue
                # Retain existing context guard and reject clipped source glyphs
                # touching the measured player boundary.
                if b[1]==0 and np.asarray(crop.convert('L'))[0].max()>=135:continue
                if any(old.base.overlap(b,z['roi'])>.75 for z in out):continue
                out.append(q|{'track_roi':t['bbox'],'track_score':t['score'],'layout':layout,'rail_context':context,'location_evidence':e})
                if len(out)>=8:return out
    return out
def read(crop):
    p=old.shared.pp_fast(crop,F,True);v=p['value'];f=fast_stage(crop) if v is not None else {'value':None}
    if f['value'] is not None and f['value']!=v:v=None
    return {'value':v,'pp_inferences':p['pp_inferences'],'pp':p,'fast':f}
def empty(reason):
    return {'value':None,'roi':None,'attempts':[],'reason':reason,'accepted_game_state':None}
def predict(im,receipt,expected_receipt_sha256,reader=read):
    start=time.perf_counter_ns();err=gate(im,receipt,expected_receipt_sha256)
    out={f:empty(err or 'mapped_field_not_implemented') for f in CORE}
    if err:return {'status':'unsupported_or_unverified_viewport','fields':out,'reason':err,'game_state':None,'qualification_allowed':False,'elapsed_ms':(time.perf_counter_ns()-start)/1e6}
    view=View(im,receipt['player_viewport_xyxy']);q=out[F];q['reason']='no_admitted_source_scaled_stage_pair'
    for a in proposals(view):
        b=a['roi'];rb=reader(view.crop(b))
        q['attempts'].append(a|{'viewport_local_roi':b,'roi':view.absolute(b),'source_track_roi':view.absolute(a['track_roi']),'eligible':True,'attempted':True,'readback':rb})
    vals={a['readback']['value'] for a in q['attempts'] if a['readback']['value'] is not None}
    if len(vals)==1:
        v=next(iter(vals));a=next(q for q in q['attempts'] if q['readback']['value']==v);q.update(value=v,roi=a['roi'],reason='source1024_scaled_track_complete_pair')
    return {'status':'diagnostic_source1024_stage_only','fields':out,'source_viewport':view.box,'geometry_scale':'4/5','whole_frame_resized':False,'qualification_allowed':False,'game_state':None,'elapsed_ms':(time.perf_counter_ns()-start)/1e6}
def configure():old.configure();return predict
