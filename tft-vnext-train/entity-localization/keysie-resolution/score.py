"""Same-scene resolution transfer, not a new independent test unit."""
import argparse,json,hashlib,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'damage-row-repeat'));from repeat_rows import locate as repeat
sys.path.insert(0,str(E/'damage-row-repeat-fast'));from fast_repeat import locate as fast
sys.path.insert(0,str(E/'damage-title-gate'));from title_gate import run as auto
sys.path.insert(0,str(E/'damage-trait-evidence'));from damage import locate as prior,read_number
sys.path.insert(0,str(E.parent/'pretrained-ocr'));from probe import Reader
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iou(a,b):
 z=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return z/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-z)
def match(a,b):
 if not a or not b:return []
 q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def go(ref,root,upgrade,digest):
 assert sha(ref)==digest;d=json.loads(ref.read_text());x=next(v for v in d if 'same_scene_upgrade_review' in v);g=x['same_scene_upgrade_review'];l=x['luna_independent']['damage_upgrade']
 f=json.loads((P/'private/protocol.json').read_text());assert all(sha(P/k)==v for k,v in f['code_sha256'].items());reader=Reader();out={}
 paths=[(root/(x['source_group']+'.jpg'),x['source_sha256'],x['native_size'],.5),(upgrade,g['source_sha256'],g['native_size'],1)]
 for source,expected,size,scale in paths:
    assert sha(source)==expected;vp=[0,0,*size];gt={}
    for name,review in [('root',g),('luna',l)]:
        gt[name]=[dict(row_bbox=[round(v*scale) for v in r['row_bbox']],value=r['value']) for r in review['rows']]
    assert [r['value'] for r in gt['root']]==[r['value'] for r in gt['luna']]
    methods={'prior':lambda im:prior(im),'repeat':lambda im:repeat(im,scene='damage_panel_visible',viewport=vp),'cached_repeat':lambda im:fast(im,scene='damage_panel_visible',viewport=vp)}
    results={};timing={k:[] for k in methods};first={}
    for rep in range(7):
      for k in list(methods)[::1 if rep%2 else -1]:
        st=time.perf_counter();raw=source.read_bytes();z=hashlib.sha256(raw).hexdigest();assert z==expected
        import io
        with Image.open(io.BytesIO(raw)) as im:
            assert list(im.size)==size;a=methods[k](im);j=json.dumps(a,allow_nan=False)
        ms=(time.perf_counter()-st)*1000
        if rep:
            assert first[k]==j;timing[k].append(ms)
        else:first[k]=j
    assert first['repeat']==first['cached_repeat']
    for k in methods:
       a=json.loads(first[k]);scores={}
       with Image.open(source) as im:
          for reviewer,r in gt.items():
            matches=match([z['row_bbox_xyxy'] for z in a],[z['row_bbox'] for z in r]);s=dict(refs=len(r),matches=len(matches),number_exact=0,number_wrong=0,number_withheld=0)
            for i,j in matches:
                v=read_number(im,a[i]['number_bbox_candidate'],reader);s['number_withheld' if v is None else 'number_exact' if v==r[j]['value'] else 'number_wrong']+=1
            scores[reviewer]=s
       results[k]=dict(proposals=len(a),reviewers=scores,full_geometry_p50_p95_ms=[round(float(v),1) for v in np.percentile(timing[k],[50,95])])
    # Locale alias strings were not frozen before this prospective source. The gate's default
    # supported English title remains unchanged; test as explicit unsupported-locale abstention.
    tt=[];baseline=None
    for rep in range(7):
       st=time.perf_counter();r=auto(source.read_bytes(),vp,reader);enc=json.dumps(r,allow_nan=False);ms=(time.perf_counter()-st)*1000
       if rep:assert baseline==enc;tt.append(ms)
       else:baseline=enc
    out[str(size[0])]=dict(reference_basis='independently reviewed higher raster' if scale==1 else 'higher raster reviews geometrically projected by 0.5; not independent low-res geometry/number labels',methods=results,cached_original_exact_parity=True,auto_title_gate=dict(locale_supported=False,checked_lines=r['title_evidence']['checked'],auto_candidate=r['damage_pane_candidate'],title_candidate_present=r['title_evidence']['title_candidate'] is not None,rows=len(r['row_candidates']),p50_p95_ms=[round(float(v),1) for v in np.percentile(tt,[50,95])]))
 return dict(scope='One actual Russian damage scene, source preview 640 and exact same-scene 1280 upgrade. Nine shared visible values independently reviewed at 1280; low-res geometry is only 0.5 projection (not independent labels). Frozen prior/repeat/cache paths, caller verifies damage-pane before row search. English gate unchanged: Russian aliases not frozen, no exact accent-ambiguous title adjudication or forced fallback. Rows are machine geometry/numeric candidates, no known state or champion identity. Six warm calls per arm full file/hash/decode/geometry+JSON, excludes numeric OCR; title gate includes title OCR. Same scene only, not two independent sources.',by_width=out)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('ref',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('upgrade',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.ref,a.source_dir,a.upgrade,a.sha256),indent=2))
