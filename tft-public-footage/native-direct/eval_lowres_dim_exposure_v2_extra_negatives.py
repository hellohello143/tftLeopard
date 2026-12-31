"""Additional generated dim false stage bar/text controls on old dev/staged only."""
import collections,json
from pathlib import Path
from PIL import ImageDraw,ImageEnhance
from eval_stage_crosscheck import datasets,sha
from eval_lowres_dev import down
from eval_native720_stage_track_negatives import no_stage_rail,text
from eval_native720_stage_track_dev import erased
import lowres_dim_exposure_v2 as new
from lowres_dim_exposure_candidate import base,F

def main():
    new.configure();counts=collections.defaultdict(collections.Counter);audit=collections.Counter()
    for k,rows in datasets().items():
        for im,r in rows:
            if r['status']!='agreed_readable':continue
            e=erased(im,r['rater1_tight_roi_xyxy']);x=text(e,(685,18));a=no_stage_rail(im);d=ImageDraw.Draw(a);d.rectangle((620,43,915,48),fill=(6,11,15));d.rectangle((742,44,914,47),fill=(66,172,186));a=text(a,(637,19));
            for kind,z in [('dim_unrelated_text',x),('dim_fake_progress_bar',a)]:
                z=ImageEnhance.Brightness(down(z,True)).enhance(.45);b=base.predict(z)['fields'][F[0]]['value'];q=new.predict(z)['fields'][F[0]]['value'];counts[k,kind,'base']['withheld' if b is None else 'false_candidate']+=1;counts[k,kind,'exposure_v2']['withheld' if q is None else 'false_candidate']+=1;audit['incremental_false' if b is None and q is not None else 'no_incremental_false']+=1
    print(json.dumps(dict(scope='Prior 14 readable-stage native-size old dev/staged sources transformed to dim 640 JPEG after stage erased and unrelated text/fake progress bar, 28 correlated generated hidden-stage controls; not actual hidden planner prevalence. No prospective source touched.',code_sha256=sha(Path(new.__file__)),counts={'/'.join(k):dict(v) for k,v in counts.items()},audit=dict(audit)),indent=2))
if __name__=='__main__':main()
