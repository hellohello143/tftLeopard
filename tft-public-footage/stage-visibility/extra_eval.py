"""Additional source-disjoint exact-image diagnostics and native ROI profile comparison."""
from evaluate import *
from localizer import iou

def load_gate():
    m=json.loads((PRIV/'freeze.json').read_text());assert sha(PRIV/'stage-visibility.joblib')==m['sha256'];return joblib.load(PRIV/'stage-visibility.joblib')
def main():
    loc,scene=prior_models();g=load_gate();exp=P.parent/'identity-expansion';rows=[r for r in json.loads((exp/'manifest.json').read_text()) if r['split']=='fresh_exact_real_eval'];out=[]
    previous={r['image_sha256_from_lfs'] for r in json.loads((RF/'manifest.json').read_text())};old={r['source_sha256'] for r in json.loads((W/'tft-vnext-train/root-benchmark/prediction-inputs.json').read_text())}
    assert not {r['image_sha256_from_lfs'] for r in rows}.intersection(previous|old)
    for r in rows:
        im=read(exp/'private'/r['local_name'],r['image_sha256_from_lfs']);a=predict_frame(g,loc,scene,im);out.append(dict(source=r['local_name'],source_sha256=r['image_sha256_from_lfs'],**a))
    dump(PRIV/'fresh-label-free.json',out);print('fresh predictions frozen',sha(PRIV/'fresh-label-free.json'),flush=True)
    # Native profile is already frozen and rejected all fields; compare diagnostic (unaccepted) candidate geometry only.
    vp=W/'tft-vnext-train/visual-acquisition';native=[]
    for r in json.loads((vp/'copilot-example-manifest.json').read_text()):
        im=read(vp/'private'/r['local_name'],r['sha256']);norm=normalize_frame(im,NATIVE_PROFILE['name']);d=raw_candidates(loc,norm)
        for f,p in d.items():native.append({'local_name':r['local_name'],'source_sha256':r['sha256'],'field_id':f,'diagnostic_proposal':source_box(p['diagnostic_roi'],im.size),'accepted_layout':p['roi'] is not None})
    dump(PRIV/'native-diagnostic-geometry.json',native)
    t={(r['local_name'],r['field_id']):r for r in json.loads((vp/'PRIVATE-copilot-outer-rois.json').read_text())};z=collections.defaultdict(collections.Counter)
    for a in native:
        v=t[a['local_name'],a['field_id']];assert a['source_sha256']==v['source_sha256'];c=z[a['field_id']];c['n']+=1;b=v['outer_roi_xyxy_native'];c['manual_visible']+=b is not None;c['diag_iou_ge_0_5']+=b is not None and iou(a['diagnostic_proposal'],b)>=.5;c['any_layout_accept']+=a['accepted_layout'];c['layout_on_hidden']+=b is None and a['accepted_layout']
    res=json.loads((P/'aggregate-results.json').read_text());res['native_manual_coarse_geometry_comparison']={f:dict(c) for f,c in z.items()};res['fresh_exact_sources']=len(rows);res['fresh_prediction_sha256']=sha(PRIV/'fresh-label-free.json');res['fresh_label_availability']='numeric OCR truth pending independent manual review; exact source disjoint, date family overlap, not game independent';dump(P/'aggregate-results.json',res)
    print(json.dumps(res['native_manual_coarse_geometry_comparison'],indent=2),flush=True)
if __name__=='__main__':main()
