"""Old source-derived 640 stage shifts, hidden and malformed controls only."""
import collections,json,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageEnhance
from eval_stage_crosscheck import datasets,sha,stat
from eval_lowres_dev import down,truth,status
from eval_native720_stage_track_dev import translated,erased
from eval_native720_stage_track_negatives import text,no_stage_rail
import lowres_stage_track_candidate as new
from lowres_stage_track_candidate import base,F

def main():
    new.configure();refs=truth();counts=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);audit=collections.Counter();fns={'v32':base.predict,'source_track':new.predict}
    def measure(group,arm,src,gt):
        outputs={}
        for k,fn in fns.items():
            t=time.perf_counter_ns();z=fn(src);times[group,arm,k].append((time.perf_counter_ns()-t)/1e6);outputs[k]=z;counts[group,arm,k][status(z['fields'][F]['value'],gt)]+=1
        a,b=outputs.values();
        for f in base.FIELDS[1:]:assert a['fields'][f]==b['fields'][f];audit['economy_dict_exact']+=1
        if a['fields'][F]['value'] is not None:assert a['fields'][F]==b['fields'][F];audit['existing_stage_exact']+=1
    for group,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[group,i][F]
            for jpeg in (False,True):measure(group,'jpeg73' if jpeg else 'plain',down(im,jpeg),gt)
            if gt[0]!='agreed_readable':continue
            for n,dx,dy in [('left_shift',-75,8),('right_shift',85,5),('lower_shift',38,20)]:
                z=translated(im,dx,dy);measure(group,n,down(z,True),gt)
            b=r['rater1_tight_roi_xyxy'];a=erased(im,b);measure(group,'stage_erased',down(a,True),('agreed_hidden',None));measure(group,'shifted_erased',down(translated(a,85,5),True),('agreed_hidden',None))
            c=text(a,(685,18));measure(group,'unrelated_text',down(c,True),('agreed_hidden',None));d=no_stage_rail(im);dr=ImageDraw.Draw(d);dr.rectangle((620,43,915,48),fill=(6,11,15));dr.rectangle((742,44,914,47),fill=(66,172,186));d=text(d,(637,19));measure(group,'fake_progress_bar',down(d,True),('agreed_hidden',None))
    print(json.dumps(dict(scope='Prior known nine live dev and sixteen staged 1280 sources downsampled to original640 pixels (plain/JPEG73), generated translated top HUD and erased/fake bar/unrelated text controls before downsampling. Never source-stage trained on or reread new scored 640 groups. Same economic fields and existing stage policy preserved. Timing first full call, tiny correlated cohort, not representative.',code_sha256=sha(Path(new.__file__)),audit=dict(audit),counts={'/'.join(k):dict(v) for k,v in counts.items()},full_call_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
