"""Aggregate trace for disclosed historical development pair, no raw boxes."""
from evaluate import *
from same_coin import eligible
a.configure();refs=truth();s=collections.Counter()
for g,rows in datasets().items():
    for i,(im,r) in enumerate(rows):
        gt=refs[g,i][F]
        if gt[0]!='agreed_readable':continue
        for k,z in [('plain',down(im)),('jpeg73',down(im,True)),('dim70',ImageEnhance.Brightness(down(im,True)).enhance(.7))]:
            p=a.base.predict(z)
            if p['fields'][F]['value'] is not None or not p.get('panel_eligible'):continue
            pan=p['panel_geometry_source_origin_xy'];qs=a.adaptive_coin_pairs(z,{'panel_origin_xy':pan})
            if len(qs)!=2:continue
            x,y=qs;s['two_pair_visible_miss']+=1;s['identical_token_rect']+=int(x['roi']==y['roi']);s['identical_guard_rect']+=int(x['guard_roi']==y['guard_roi'])
            def cont(q,r):return q[0]<=r[0] and q[1]<=r[1] and q[2]>=r[2] and q[3]>=r[3]
            s['nested_coin_bboxes']+=int(cont(x['coin_roi'],y['coin_roi']) or cont(y['coin_roi'],x['coin_roi']))
            s['old_coin_iou_below_merge_threshold']+=int(v2.overlap(x['coin_roi'],y['coin_roi'])<=.50)
            s['both_original_numeric_readbacks_match_reference']+=int(all(v2.local_views(z,q['roi'],F,q['guard_roi'])['value']==gt[1] for q in qs))
            s['single_component_lineage_verified']+=int(eligible(z,pan,qs))
print(json.dumps({'scope':'Post-disclosure prior gold development evidence only; aggregate predicates, no coordinates/source IDs/values.','counts':dict(s)},indent=2))
