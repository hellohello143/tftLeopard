"""Prior known source stages with generated track shifts and hidden controls."""
import collections,json,time
from pathlib import Path
from PIL import Image,ImageDraw
from eval_stage_crosscheck import datasets,sha,stat
from eval_lowres_dev import truth,status
import native720_stage_track_fallback as new
from native720_stage_track_fallback import base
F=new.F

def translated(im,dx,dy):
    b=(330,0,940,76);crop=im.crop(b);a=im.copy();a.paste(im.crop((330,80,940,156)),(330,0));a.paste(crop,(330+dx,dy));return a

def erased(im,b):
    x,y,X,Y=b;a=im.copy();patch=im.crop((max(0,x-4),y,max(1,x-2),Y)).resize((X-x,Y-y));a.paste(patch,(x,y));return a

def main():
    new.configure();refs=truth();scores=collections.defaultdict(collections.Counter);det=collections.Counter();times=collections.defaultdict(list);fns={'v38':base.predict,'track_fallback':new.predict}
    def test(group,arm,im,gt):
        for k,fn in fns.items():
            t=time.perf_counter_ns();z=fn(im);times[group,arm,k].append((time.perf_counter_ns()-t)/1e6);scores[group,arm,k][status(z['fields'][F]['value'],gt)]+=1
    for group,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[group,i][F];tt=new.tracks(im)
            if gt[0]=='agreed_readable':det[group+'_'+'visible_track_found']+=int(bool(tt));det[group+'_visible_total']+=1
            test(group,'ordinary',im,gt)
            if gt[0]!='agreed_readable':continue
            for n,dx,dy in [('left_shift',-75,8),('right_shift',85,5),('low_shift',38,20)]:test(group,n,translated(im,dx,dy),gt)
            b=r['rater1_tight_roi_xyxy'];test(group,'stage_erased',erased(im,b),('agreed_hidden',None));test(group,'shifted_stage_erased',translated(erased(im,b),85,5),('agreed_hidden',None))
    print(json.dumps(dict(scope='Previously designated nine live-dev and sixteen staged 1280 sources. Artificial translations of full top HUD strip and erased-stage controls, not additional actual matches or natural hidden scenes. New fallback only for base withheld. Original V3.8 code unchanged. All prior prospectively scored source cohorts untouched.',code_sha256=sha(Path(new.__file__)),track_presence=dict(det),counts={'/'.join(k):dict(v) for k,v in scores.items()},full_call_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
