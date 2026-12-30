"""Post-freeze actual static-crop diagnostics. First seven staged/Dec contextual
observations are seen-development regression. Fresh creator-context candidate
is reported separately, not direct canonical identity truth. All source rows,
features and query rankings remain private."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from dense_feature_eval import ROOT,Embedder,MobileEmbedder,feature,ranking_scores,compressed,metrics,SIZE

def square_rgb(roi):
    # Preserve physical crop proportions in the square-input backbone.
    a=np.asarray(roi.convert('RGB'));border=np.r_[a[:min(3,len(a))].reshape(-1,3),a[-min(3,len(a)):].reshape(-1,3),a[:,:min(3,a.shape[1])].reshape(-1,3),a[:,-min(3,a.shape[1]):].reshape(-1,3)]
    b=Image.new('RGB',(SIZE,SIZE),tuple(int(x) for x in np.median(border,axis=0)))
    r=ImageOps.contain(roi,(SIZE,SIZE),Image.Resampling.LANCZOS);b.paste(r,((SIZE-r.width)//2,(SIZE-r.height)//2));return np.array(b)
def load_query_rows(sources,manifest,context=False,only_candidate=None):
    out=[]
    for row in json.loads(manifest.read_text()):
        if 'boxes' in row:
            for box in row['boxes']:
                name=box.get('candidate_identity_human_name')
                if name!=only_candidate:continue
                x={'identity_human_name':name,'bbox_xyxy_half_open':box['bbox_xyxy_half_open'],'crop_rgb_sha256':box['rgb_crop_sha256']};out.append(row|x)
        else:
            n=row.get('candidate_identity_human_name') if context else row.get('identity_human_name')
            if n is None:continue
            out.append(row|{'identity_human_name':n})
    q=[]
    catalog=json.loads((ROOT/'catalog.json').read_text());names={r['display_name_en_US']:r['canonical_id'] for r in catalog['rows'] if len(r['same_name_ids'])==1}
    for row in out:
        path=sources/row['source_file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==row['source_sha256'];im=Image.open(path).convert('RGB');assert list(im.size)==row['source_dimensions'];roi=im.crop(row['bbox_xyxy_half_open']);assert hashlib.sha256(roi.tobytes()).hexdigest()==row['crop_rgb_sha256']
        q.append({'rgb':square_rgb(roi),'id':names[row['identity_human_name']],'group':row['source_group'],'source_sha256':row['source_sha256'],'bbox':row['bbox_xyxy_half_open']})
    return q

def main():
    p=argparse.ArgumentParser();p.add_argument('--backbone',choices=['mobilenet','dino'],required=True);p.add_argument('--sources',type=Path,required=True);p.add_argument('--seen-staged',type=Path,required=True);p.add_argument('--seen-context',type=Path,required=True);p.add_argument('--fresh-context',type=Path,required=True);args=p.parse_args()
    frozen=ROOT/('PUBLIC-DENSE-3D-AGGREGATE.json' if args.backbone=='dino' else 'PUBLIC-DENSE-MOBILE-AGGREGATE.json');a=json.loads(frozen.read_text());hashes={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in {'seen_staged':args.seen_staged,'seen_context':args.seen_context,'fresh_context':args.fresh_context}.items()}
    with np.load(ROOT/'private'/('dense-feature-cache-'+args.backbone)/'gallery.npz',allow_pickle=False) as f:g={k:f[k] for k in f.files}
    ids=set(g['labels']);ids.discard('')
    seen=load_query_rows(args.sources,args.seen_staged)
    oldcontext=load_query_rows(args.sources,args.seen_context,context=True,only_candidate="K'Sante")
    fresh=load_query_rows(args.sources,args.fresh_context,context=True)
    emb=Embedder() if args.backbone=='dino' else MobileEmbedder(); details={}
    target_tag='fresh_Dec_contextual' if args.backbone=='mobilenet' else 'seen_other_backbone_Dec_contextual'
    cohorts={'seen_staged':seen,'seen_Dec_contextual':oldcontext,target_tag:fresh}
    out={'backbone':args.backbone,'scope':('Post-freeze visual diagnostics. Staged seven and Dec K’Sante are seen-development. Dec contextual Baron source is distinct but not direct-name or live patch truth; '+('first scored by MobileNet here.' if args.backbone=='mobilenet' else 'already scored by MobileNet; this DINO candidate was predeclared before those outcomes, but Baron is no longer a fresh source.')+' No model tuning/selection from actual outputs. No trusted assignment.'),'frozen_dense_aggregate_sha256':hashlib.sha256(frozen.read_bytes()).hexdigest(),'counts':{k:len(v) for k,v in cohorts.items()},'results':[]}
    for cohort,qs in cohorts.items():
        if not qs:continue
        rgbs=[x['rgb'] for x in qs];ds=[];lat=[]
        for rgb in rgbs:
            t=time.perf_counter_ns();d,ms=emb.batch([rgb]);ds.append(d[0]);lat.append((time.perf_counter_ns()-t)/1e6)
        q={'dino':np.array(ds),'palette':np.stack([feature(x,None) for x in rgbs]),'labels':np.array([x['id'] for x in qs]),'latency_ms':np.array(lat),'kinds':np.array(['known']*len(qs))}
        for experiment in a['experiments']:
            if experiment['open_set_id_disjoint']:continue
            mode=experiment['mode'];internal='dino' if mode=='mobilenet' else mode;th=experiment['threshold'];labels,scores,_=ranking_scores(g,q,ids,internal)
            idx=np.argsort(-scores,axis=1,kind='stable')[:,:3];rows=[]
            for i,ix in enumerate(idx):rows.append({'label':qs[i]['id'],'kind':'known','ranks':[(str(labels[j]),float(scores[i,j]))for j in ix],'ms':float(lat[i])})
            out['results'].append({'cohort':cohort,'mode':mode,'source_groups':len({x['group'] for x in qs}),'threshold_frozen':th,'diagnostic_agreement':metrics(compressed(rows),th),'trusted_identity_assignments':0})
            details[cohort+'|'+mode]=rows
    (ROOT/'private'/('dense-'+args.backbone+'-diagnostic-private.json')).write_text(json.dumps({'manifest_hashes':hashes,'details':details},indent=2)+'\n')
    (ROOT/('PUBLIC-DENSE-'+args.backbone.upper()+'-DIAGNOSTIC-AGGREGATE.json')).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
