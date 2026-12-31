"""Extra old-only hidden gold controls: coin erased, neighboring badges/text,
and competing coin hypotheses. Exact duplicated lookalike is ambiguous, not
evidence of hidden gold; evaluate separately as synthetic stress only."""
import collections,json
from pathlib import Path
from PIL import ImageDraw,ImageFont
from eval_stage_crosscheck import datasets,sha,D
from eval_lowres_dev import truth,down
from eval_lowres_gold_adaptive_dev import synthetic
import lowres_gold_adaptive_candidate as new
from lowres_gold_adaptive_candidate import base,F
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def main():
    new.configure();refs=truth();counts=collections.defaultdict(collections.Counter);audit=collections.Counter();rois={}
    for k,rf in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/rf).read_text())['rows']:rois[k,r['source_sha256'],r['field']]=r
    def test(k,kind,z):
        a=base.predict(z)['fields'][F]['value'];b=new.predict(z)['fields'][F]['value']
        counts[k,kind,'base']['withheld' if a is None else 'false_candidate']+=1
        counts[k,kind,'adaptive']['withheld' if b is None else 'false_candidate']+=1
        audit['incremental_false' if a is None and b is not None else 'no_incremental_false']+=1
    for k,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            if refs[k,i][F][0]!='agreed_readable':continue
            x,y,X,Y=rois[k,r['source_sha256'],F]['rater1_tight_roi_xyxy'];h=Y-y;w=X-x
            # Replace nearby complete coin/number plate with dark UI pixels.
            blank=im.copy();b=ImageDraw.Draw(blank);b.rectangle((x-25,y-5,X+27,Y+5),fill=(22,29,30))
            for kind,word in [('neighbor_xp','XP 12'),('neighbor_streak','3/5'),('neighbor_text','LV 9'),('neutral_badge','99')]:
                z=blank.copy();d=ImageDraw.Draw(z);d.rounded_rectangle((x-19,y+1,x-10,y+h-1),radius=2,fill=(125,130,135));d.text((x,y-2),word,font=ImageFont.truetype(FONT,max(9,h)),fill=(216,221,217));test(k,kind,down(z,True))
            z=blank.copy();d=ImageDraw.Draw(z);d.text((x-20,y-2),'XP',font=ImageFont.truetype(FONT,max(9,h)),fill=(202,165,87));d.text((x,y-2),'27',font=ImageFont.truetype(FONT,max(9,h)),fill=(214,230,220));test(k,'warm_xp_text',down(z,True))
            z=blank.copy();d=ImageDraw.Draw(z);d.ellipse((x-16,y,x-9,Y),fill=(216,150,75));d.text((x,y-2),'12/36',font=ImageFont.truetype(FONT,max(9,h)),fill=(213,220,214));test(k,'warm_badge_xp_fraction',down(z,True))
    print(json.dumps(dict(scope='Six fabricated hidden-gold replacements each on eight prior readable source plates (two real live dev and six staged), downsampled/JPEG73, no prospective source. No true gold coin remains. Neighbor text, XP, streak, neutral badge and warm XP controls.',code_sha256=sha(Path(new.__file__)),counts={'/'.join(k):dict(v) for k,v in counts.items()},audit=dict(audit)),indent=2))
if __name__=='__main__':main()
