"""V3.5 speed experiment: identical V3.4 admission, exact ROI-only gradient computation.
No threshold or prediction changes expected. Separately verified against frozen V3.4.
"""
from direct_fast_predictor import *
from coin_anchor_predictor import coin_token_pairs
import native_direct_predictor as shared

def panel_candidates_roi(im):
    """Look for dark top rail across lower strip, repeated five-slot vertical dividers.
    Geometry search, no player/state identity, no OCR. Approximate x-origin/scale/y rails
    cover observed development and official staged layouts, not a learned pixel template.
    """
    scaled=im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)
    # The earliest consumed vertical gradient is at output row 288. Crop
    # from 287 so every consulted vertical predecessor is identical.
    ybase=287
    a=np.asarray(scaled.crop((0,ybase,640,360)),np.float32)/255
    g=a.mean(-1)
    dx=np.max(np.abs(np.diff(a,axis=1,prepend=a[:,:1])),axis=2)
    dy=np.max(np.abs(np.diff(a,axis=0,prepend=a[:1])),axis=2)
    H,W=g.shape;out=[]
    from scipy.ndimage import maximum_filter1d
    pairs=np.array([(x0,cw) for x0 in range(75,121,5) for cw in (64,67,70) if x0+66+5*cw<=W-12],dtype=int);xs=pairs[:,0];cws=pairs[:,1];first=xs+66;right=first+5*cws;widths=right-xs;bound=first[:,None]+cws[:,None]*np.arange(6)[None,:]
    for absolute_y in (290,294,298,302):
        y=absolute_y-ybase
        row=y+16;rail=(g[y+2:min(row,y+13)]<.30).mean(0);rp=np.r_[0.,np.cumsum(rail,dtype=np.float64)];tp=np.pad(np.cumsum(dy[max(0,y-2):y+4],axis=1,dtype=np.float64),((0,0),(1,0)));vp=maximum_filter1d(dx[row:min(H,row+43)].mean(0),7,mode='nearest');ep=maximum_filter1d(dx[row:min(H,row+40)].mean(0),7,mode='nearest')
        dark=(rp[right]-rp[xs])/widths;top=((tp[:,right]-tp[:,xs])/widths).max(0);divs=vp[bound];div=divs.mean(1);spread=(divs>.08).mean(1);edge=np.minimum(ep[xs],ep[right]);score=dark*.45+np.minimum(1,top/.15)*.15+np.minimum(1,div/.14)*.22+spread*.1+np.minimum(1,edge/.10)*.08
        for i in np.argsort(-score)[:4]:out.append({'score':float(score[i]),'rail_dark':float(dark[i]),'top_edge':float(top[i]),'divider_mean':float(div[i]),'divider_fraction':float(spread[i]),'outer_edge':float(edge[i]),'panel_origin_xy':[int(xs[i]*2),absolute_y*2],'card_start_x':int(first[i]*2),'card_width':int(cws[i]*2),'panel_right':int(right[i]*2),'row_top':(row+ybase)*2})
    out.sort(key=lambda x:x['score'],reverse=True);return out[:4]


def predict_fast_base(image:Image.Image,diagnostic_all_fields=False):
    start=time.perf_counter_ns();p,policy=load();image=image.convert('RGB')
    if image.size!=(1280,720):return {'status':'unsupported_viewport','fields':{f:{'value':None,'roi':None,'attempts':[]} for f in FIELDS},'elapsed_ms':(time.perf_counter_ns()-start)/1e6,'game_state':None}
    t0=time.perf_counter_ns();pan=panel_candidates_roi(image)[0];shop_ok=panel_gate(pan,policy);t1=time.perf_counter_ns();out={};st=[]
    # Fast stage reading first for all three location-supported candidates; only PP fallback
    # when there is no unique fast-agreement outcome. Different fast values are conflicting.
    from predictor import read_stage as fast_stage
    for q in candidate_boxes(image,'phase.round_raw',p['glyph_hypotheses']['phase.round_raw'])[:3]:
        b=q['roi'];crop=image.crop(b);e=stage_location_evidence(crop);run=e['eligible'] or diagnostic_all_fields;a=fast_stage(crop) if run else {'value':None,'reason':'location_withheld'};st.append(q|{'eligible':e['eligible'],'location_evidence':e,'readback':a|{'pp_inferences':0},'attempted':run})
    initial={x['readback']['value'] for x in st if x['eligible'] and x['readback'].get('value') is not None}
    if not initial:
        for x in st:
            if not x['eligible'] and not diagnostic_all_fields:continue
            a=pp_fast(image.crop(x['roi']),'phase.round_raw',True);x['readback']={'value':a['value'],'score':a['score'],'method':'complete_stage_token_pp','pp':a,'pp_inferences':a['pp_inferences']};
    w=select(st);out['phase.round_raw']={'value':w['readback']['value'] if w else None,'roi':w['roi'] if w else None,'reason':'complete_stage_location_candidate' if w else 'stage_conflict_or_withheld','attempts':st,'accepted_game_state':None};t2=time.perf_counter_ns()
    for f in ('lobby.level','economy.gold'):
        results=[];groups=[]
        if shop_ok or diagnostic_all_fields:
            search=region_shift(pan,f);h=hints_shift(p,pan,f);props=candidate_boxes(image,f,h,search_region=search)
            for q in props[:(5 if f=='lobby.level' else 3)]:
                group=complete_group(image,q['roi'],search,f)
                if group['roi'] is None or not group['complete']:continue
                if any(overlap(group['roi'],x['group']['roi'])>.72 for x in groups):continue
                groups.append(q|{'group':group});
                if len(groups)>=3:break
            # Deduplicate complete token hypotheses; each readback on tight complete group, not broad UI panel.
            for q in groups:
                a=group_read(image,f,q['group']);results.append(q|{'eligible':shop_ok,'readback':a,'attempted':True})
        w=select(results);out[f]={'value':w['readback']['value'] if w else None,'roi':w['readback'].get('geometry_roi',w['roi']) if w else None,'reason':'shop_geometry_and_independent_complete_token' if w else 'shop_or_complete_token_withheld','attempts':results,'accepted_game_state':None}
    t3=time.perf_counter_ns();return {'status':'research_candidate_only','fields':out,'panel_geometry_evidence':pan,'panel_eligible':shop_ok,'viewport':[0,0,1280,720],'game_state':None,'elapsed_ms':(t3-start)/1e6,'phase_ms':{'load':(t0-start)/1e6,'panel':(t1-t0)/1e6,'stage':(t2-t1)/1e6,'economy':(t3-t2)/1e6}}

def predict(image, diagnostic_all_fields=False):
    st=time.perf_counter_ns();out=predict_fast_base(image,diagnostic_all_fields)
    if out['status']!='research_candidate_only' or not out['panel_eligible']:return out
    f='economy.gold';z=out['fields'][f];old=z['value']
    z.update(value=None,roi=None,reason='coin_anchor_required_for_every_gold_value')
    pairs=coin_token_pairs(image,out['panel_geometry_evidence'])
    if len(pairs)==1:
        q=pairs[0];a=shared.pp_fast(image.crop(q['roi']),f,False);g=shared.pp_fast(image.crop(q['guard_roi']),f,False)
        val=a['value'] if a['value'] is not None and a['value']==g['value'] else None
        if old is not None and old!=val:val=None
        z['attempts'].append(dict(**q,eligible=True,attempted=True,geometry_score=0.,readback={'value':val,'pp_inferences':2},method='mandatory_coin_spatial_consensus'))
        if val is not None:z.update(value=val,roi=q['roi'],reason='coin_confirmed_complete_spatial_consensus')
    out['elapsed_ms']=(time.perf_counter_ns()-st)/1e6
    return out
