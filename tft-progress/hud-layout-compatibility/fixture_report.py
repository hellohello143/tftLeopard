"""Generated counterfactual metadata-only versus visual-only versus both."""
import json,collections,copy
from test_layout import fixture,sig,h
from layout_gate import *
def main():
    im,m,v,r,model=fixture('A');b,mb,vb,_,_=fixture('B')
    cases=[]
    def add(name,im,m,v,r,oracle):cases.append((name,im,m,v,r,oracle))
    add('supported_A',im,m,v,r,'A');add('supported_B',b,mb,vb,r,'B')
    add('metadata_absent',im,{},v,r,'A')
    q=copy.deepcopy(v);q['observations'][0].update(status='occluded',bbox=None);add('visual_anchor_occluded',im,m,q,r,'A')
    add('wrong_metadata_profile',im,dict(m,signature=sig('B')),v,r,'A')
    w=copy.deepcopy(v);w['observations']=copy.deepcopy(vb['observations']);add('wrong_visual_profile',im,m,w,r,'A')
    add('unsupported_era_visual_mimic',im,dict(m,signature=dict(sig('A'),set_id='synthetic_historical')),v,r,None)
    q=copy.deepcopy(v);q['observations'][0]['bbox']=[500,10,600,17];add('unsupported_geometry_modern_claim',im,m,q,r,None)
    add('source_metadata_unverified',im,dict(m,build_independently_verified=False),v,r,'A')
    add('conflicting_visual_reviewer',im,m,dict(v,reviewer_id=m['reviewer_id']),r,'A')
    add('visual_frame_mismatch',im,m,dict(v,pts=15),r,'A')
    rr=copy.deepcopy(r);rr['entries'][1]['anchors']=copy.deepcopy(rr['entries'][0]['anchors']);add('ambiguous_visual_profiles',im,m,v,rr,'A')
    # Explicit trust limitation: two false but mutually compatible receipts.
    # The actual source's truth here is a synthetic unsupported assertion.
    add('both_review_receipts_intentionally_false',im,m,v,r,None)
    modes=collections.defaultdict(collections.Counter);out=[]
    for name,im,m,v,r,oracle in cases:
        a=compatible(im,m,digest(m),r,digest(r),model)
        b=visual_compatible(im,v,digest(v),r,digest(r),model)
        c=both_compatible(im,m,digest(m),v,digest(v),r,digest(r),model)
        status={}
        for k,z in [('metadata_only',a),('visual_only',b),('both',c)]:
            accepted=z['eligible'];p=z.get('profile_id');s=modes[k]
            if accepted:
                if oracle is None:q='unsupported_false_accept'
                elif p==oracle:q='correct_route'
                else:q='wrong_profile_accept'
            else:q='correct_unsupported_reject' if oracle is None else 'supported_false_reject'
            s[q]+=1;status[k]=q
        called=[];z=predict(im,m,digest(m),v,digest(v),r,digest(r),model,lambda a:called.append(True) or {})
        assert len(called)==int(c['eligible'])
        out.append({'generated_scenario':name,'oracle_supported_profile':oracle,'route_outcome':status,'both_reason':c['reason'],'predictor_invoked':z['predictor_invoked']})
    print(json.dumps({'scope':'Synthetic counterfactual metadata/anchor receipts with predefined supported profile oracle. No actual source/model inference, not real diagnostic false-accept rates. Deliberately falsified dual receipt illustrates trust limitation.','counts':dict(modes),'cases':out},indent=2))
if __name__=='__main__':main()
