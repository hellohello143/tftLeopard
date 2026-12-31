"""Additional same-slot semantic adversaries on designated prior dev/staged.
No future inputs. Controls are artificial stress, not observed game failures."""
import collections,json
from pathlib import Path
from eval_stage_crosscheck import datasets,D,sha
from eval_lowres_dev import truth,down
from eval_lowres_localized_level_dev import insert
import lowres_level_semantic_guard_v2 as new
from lowres_level_semantic_guard_v2 import base,F
NEGATIVE=('5','10','12/36','Lvl. 5/9','Rank 5','Lvl XP 5','Buy XP 5','5 HP','L. 5','Lvl.','12','等級 5/9','レベル 5/9','EXP 5')
def main():
    new.configure();refs=truth();res=collections.defaultdict(collections.Counter);rois={}
    for k,rf in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/rf).read_text())['rows']:rois[k,r['source_sha256'],r['field']]=r
    for k,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            if refs[k,i][F][0]!='agreed_readable':continue
            x,y,X,Y=rois[k,r['source_sha256'],F]['rater1_tight_roi_xyxy'];b=(x-31,y-1,X,Y+1)
            for n,s in enumerate(NEGATIVE):
                if k=='staged' and n%2:continue
                lang='tw' if '等' in s else 'jp' if 'レ' in s else 'en';a=down(insert(im,b,s,lang),True)
                for name,fn in [('base',base.predict),('semantic_guard_v2',new.predict)]:
                    o=fn(a)['fields'][F]['value'];res[k,name]['withheld' if o is None else 'false_candidate']+=1;res[k,name,'control_'+str(n)]['withheld' if o is None else 'false_candidate']+=1
    print(json.dumps(dict(scope='Fabricated bare numbers, clipped level text, rank, XP fractions and malformed localized labels placed in true level slot on old two live and six staged backgrounds. 70 correlated generated hidden-level semantic controls; no newly acquired source or proven actual false rate.',code_sha256=sha(Path(new.__file__)),counts={'/'.join(k):dict(v) for k,v in res.items()}),indent=2))
if __name__=='__main__':main()
