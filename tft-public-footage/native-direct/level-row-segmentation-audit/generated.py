"""Previously fixed artificial ink coverage and crop-oracle diagnostic."""
from pathlib import Path
import collections,json,sys,time,os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'level-lexical-oracle-audit'));sys.path.insert(0,str(P.parent/'level-ppv5-mobile-audit'))
import evaluate as e
from medium_probe import ort
from compact_pp_worker import CompactPPReader
from v5_reader import load
from rows import proposals,merged
def main():
    v5=CompactPPReader(load(P.parent/'level-ppv5-mobile-audit/private',ort))
    s=collections.defaultdict(collections.Counter)
    cases=[(k,w+' '+str(v),(w.casefold().rstrip('.') if k=='en' else w,v),h,fp,jpeg) for k,w in e.WORDS.items() for v in (5,9,10) for h in (6,8,10) for fp in e.FONTS for jpeg in (False,True)]
    cases += [('negative',w,None,h,fp,jpeg) for w in e.NEG for h in (8,10) for fp in e.FONTS for jpeg in (False,True)]
    for g,t,expected,h,fp,jpeg in cases:
        im,whole,digit=e.render(t,fp,h,jpeg,expected is not None)
        old=merged(e.level_rows(im,{'panel_origin_xy':[2*v for v in e.PAN]})+e.source_rows(im,e.PAN),[])
        new=merged(old,proposals(im,e.PAN));s[g]['cases']+=1;s[g]['extra_rows']+=len(new)-len(old)
        oc=(whole[0]-1,whole[1]-1,whole[2]+1,whole[3]+1)
        oracle=e.recognize(v5,im.crop(oc),e.parse);s[g]['oracle_'+e.classify(oracle,expected)]+=1
        # Read identical whole-label rectangle only once per static frame; exact source pixels.
        reads={tuple(b):e.recognize(v5,im.crop(b),e.parse) for b in dict.fromkeys(tuple(b) for _,b in new)}
        for name,rr in [('old',old),('extended',new)]:
            c=s[g];whole_ok=any(e.contains(b,whole) for _,b in rr);digit_ok=digit is not None and any(e.contains(b,whole) and e.contains(a,digit) for a,b in rr)
            c[name+'_any_row']+=int(bool(rr));c[name+'_whole_ink']+=int(whole_ok);c[name+'_whole_plus_digit_ink']+=int(digit_ok)
            vs={reads[tuple(b)] for _,b in rr if reads[tuple(b)] is not None};o=next(iter(vs)) if len(vs)==1 else None
            c[name+'_lexical_'+e.classify(o,expected)]+=1
            if expected:c[name+'_oracle_correct_but_proposed_not_correct']+=int(oracle==expected and o!=expected)
    print(json.dumps({'scope':'Fixed self-generated clean-canvas controls only. Label and numeral ink coverage exact containment; lexical-only OCR, no game-state admission claim.','counts':dict(s)},indent=2))
if __name__=='__main__':main()
