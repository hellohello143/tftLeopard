"""Correlated synthetic-font and old plate prefix shape study; no prospective sources."""
import collections,json,time
from pathlib import Path
from PIL import Image
from eval_stage_crosscheck import datasets,D,sha,stat
from eval_lowres_dev import truth,down
from eval_lowres_localized_level_dev import insert,CASES
import lowres_level_prefix_glyphs as glyph
import lowres_level_semantic_guard as guard
import lowres_source_v3 as v3
from lowres_level_semantic_guard import base,F
def main():
    base.configure();refs=truth();counts=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);rois={}
    for k,rf in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/rf).read_text())['rows']:rois[k,r['source_sha256'],r['field']]=r
    def test(k,im,truth):
        p=base.predict(im);rows=v3.level_rows(im,{'panel_origin_xy':[2*v for v in p['panel_geometry_source_origin_xy']]})+guard.loc.source_rows(im,p['panel_geometry_source_origin_xy']);found=[]
        for digit,full in rows:
            q=(full[0],full[1],digit[0],full[3])
            if q[2]-q[0]<3:continue
            t=time.perf_counter_ns();v,a=glyph.glyph_read(im.crop(q));times[k].append((time.perf_counter_ns()-t)/1e6)
            if v is not None:found.append(v)
        counts[k]['recognized' if found else 'withheld' if truth else 'withheld']+=1
        if found and not truth:counts[k]['false_semantic']+=1
    for k,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            if refs[k,i][F][0]!='agreed_readable':continue
            test(k+'/natural_old_prefix',down(im,True),True)
            if k!='live_dev':continue
            x,y,X,Y=rois[k,r['source_sha256'],F]['rater1_tight_roi_xyxy'];b=(x-31,y-1,X,Y+1)
            for lang,s in CASES.items():
                for n in (5,9,10):test('generated/'+lang,down(insert(im,b,s+' '+str(n),lang),True),not lang.startswith('negative'))
    print(json.dumps(dict(scope='Independent template prefix prototype with synthetic finite labels/negatives, source rows on old actual level backgrounds only. Same font families as rendering may overlap; not font-independent transfer. No actual future source touched; not deployed.',candidate_sha256=sha(Path(glyph.__file__)),bank_rows=len(glyph.bank()[0]),counts={k:dict(v) for k,v in counts.items()},glyph_read_ms={k:stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
