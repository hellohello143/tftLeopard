"""Old genuine 1280 source development and fabricated semantic controls only."""
import collections,json,time
from pathlib import Path
from eval_stage_crosscheck import datasets,D,sha,stat
from eval_lowres_dev import truth,status
from eval_lowres_localized_level_dev import insert,CASES
from eval_lowres_level_semantic_v2_negatives import NEGATIVE
import native720_level_semantic_guard_v2 as new
from native720_level_semantic_guard import base,F
import native_direct_predictor as shared
def main():
    new.configure();refs=truth();counts=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);audit=collections.Counter();rois={}
    for k,rf in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/rf).read_text())['rows']:rois[k,r['source_sha256'],r['field']]=r
    def test(k,kind,im,gt):
        out={}
        for name,fn in [('base',base.predict),('semantic_native',new.predict)]:
            t=time.perf_counter_ns();z=fn(im);times[k,kind,name].append((time.perf_counter_ns()-t)/1e6);counts[k,kind,name][status(z['fields'][F]['value'],gt)]+=1;out[name]=z
        a,b=out.values()
        for field in (shared.FIELDS[0],shared.FIELDS[2]):assert a['fields'][field]==b['fields'][field];audit['other_field_exact']+=1
        av,bv=a['fields'][F]['value'],b['fields'][F]['value']
        if av is not None:
            assert bv is None or av==bv;audit['existing_preserved' if av==bv else 'existing_withheld']+=1
    for k,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[k,i][F];test(k,'real_old',im,gt)
            if gt[0]!='agreed_readable' or k!='live_dev':continue
            x,y,X,Y=rois[k,r['source_sha256'],F]['rater1_tight_roi_xyxy'];b=(x-31,y-1,X,Y+1)
            for lang,s in CASES.items():
                for n in (5,9,10):
                    test(k,'generated_'+lang,insert(im,b,s+' '+str(n),lang),('agreed_hidden',None) if lang.startswith('negative') else ('agreed_readable',n))
            for j,s in enumerate(NEGATIVE):
                lang='tw' if '等' in s else 'jp' if 'レ' in s else 'en';test(k,'generated_malformed',insert(im,b,s,lang),('agreed_hidden',None))
    print(json.dumps(dict(scope='Original native-size previous nine real live development and sixteen staged samples, plus fabricated same-slot labels on the two old true live level plates. Exact 1280 source, projected geometry hypotheses only; all OCR and margin evidence original pixels, no prospective source re-open. Negative controls are synthetic, not observed real hidden failures; no promotion.',code_sha256=sha(Path(new.__file__)),counts={'/'.join(k):dict(v) for k,v in counts.items()},audit=dict(audit),full_call_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
