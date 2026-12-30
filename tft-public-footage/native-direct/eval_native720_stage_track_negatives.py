"""Stage fallback extra generated distractor/hidden controls on old sources only."""
import collections,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from eval_stage_crosscheck import datasets,sha
from eval_native720_stage_track_dev import erased,translated
import native720_stage_track_fallback as new
from native720_stage_track_fallback import base
F=new.F

def text(im,xy,s='7-2'):
    x,y=xy;a=im.copy();d=ImageDraw.Draw(a);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16);d.rectangle((x-2,y-1,x+35,y+18),fill=(26,34,38));d.text((x,y),s,font=font,fill=(220,224,210));return a

def no_stage_rail(im):
    a=im.copy();a.paste(im.crop((330,80,940,156)),(330,0));return a

def main():
    new.configure();stats=collections.defaultdict(collections.Counter);fallbacks=collections.Counter()
    for k,rows in datasets().items():
        for im,r in rows:
            if r['status']!='agreed_readable':continue
            e=erased(im,r['rater1_tight_roi_xyxy']);a=text(e,(685,18));b=text(translated(e,85,5),(465,12));c=no_stage_rail(im);d=ImageDraw.Draw(c);d.rectangle((620,43,915,48),fill=(6,11,15));d.rectangle((742,44,914,47),fill=(66,172,186));c=text(c,(637,19));d=no_stage_rail(im);d=text(d,(720,35));
            for n,z in [('distant_unrelated_text',a),('old_location_unrelated_text',b),('synthetic_progress_like_world_bar',c),('no_track_unrelated_text',d)]:
                a0=base.predict(z)['fields'][F]['value'];a1=new.predict(z)['fields'][F]['value'];stats[k,n,'base']['withheld' if a0 is None else 'false_candidate']+=1;stats[k,n,'fallback']['withheld' if a1 is None else 'false_candidate']+=1
                fallbacks['extra_false' if a0 is None and a1 is not None else 'unchanged_or_no_extra_false']+=1
    print(json.dumps(dict(scope='Prior 14 readable-stage dev/staged frames; four generated edited hidden-stage distractors per frame (56 correlated controls). Fake text/bar only; not real hidden gameplay. Base policy unchanged, potential false candidate from new fallback counted separately.',code_sha256=sha(Path(new.__file__)),counts={'/'.join(k):dict(v) for k,v in stats.items()},incremental=dict(fallbacks)),indent=2))
if __name__=='__main__':main()
