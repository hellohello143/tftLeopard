"""Offline replay: historical development/staged and existing artificial controls only."""
import collections,json,sys,hashlib,os,time
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from eval_lowres_level_semantic_v2_dev import new,CASES,insert,datasets,truth,D,down,status
from eval_lowres_level_semantic_v2_negatives import NEGATIVE
from third_view import verify,FIELD

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def first_gate(o, expected):
    f=o['fields'][FIELD]
    if f['value']==expected:return 'correct'
    if f['value'] is not None:return 'wrong'
    if not o.get('panel_eligible'):return 'no_own_shop_panel'
    rows=[a['readback'] for a in f['attempts'] if a.get('source')=='explicit_own_level_prefix_and_source_complete_digit']
    if not rows:return 'no_row'
    labels=[v for r in rows for v in r['whole_label_views'] if v['value'] is not None]
    if not labels:return 'no_complete_lexical_parse'
    if not any(v['value']==expected for v in labels):return 'no_lexical_parse_with_reference_digit'
    supported=[r for r in rows if 'digit_views' in r and any(v['value']==expected for v in r['whole_label_views'])]
    if not supported:return 'insufficient_lexical_corroboration'
    if not any(r['value']==expected for r in supported):return 'independent_digit_not_verified'
    return 'final_conflict'

def main():
    assert sha(Path(new.__file__)) == '2ba1e5e8398c7984dd80bba0e10ebcddb4db3ca7224d73422880478a5688e25c'
    new.configure();refs=truth();rois={};s=collections.defaultdict(collections.Counter)
    for g,rfile in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/rfile).read_text())['rows']:
            if r['field']==FIELD:rois[g,r['source_sha256']]=r.get('rater1_tight_roi_xyxy')
    def check(group,im,gt,locale=None):
        o=new.predict(im)
        if gt[0]=='agreed_readable':s['gates_'+(locale or group)][first_gate(o,gt[1])]+=1
        o2,a=verify(im,o,new.pp.pp_reader().read,new.parse_label)
        c=s[group];c.update(a);c['frames']+=1
        for p,tag in [(o,'base'),(o2,'guard')]:c[tag+'_'+status(p['fields'][FIELD]['value'],gt)]+=1
        c['outputs_changed']+=o2 is not o
        assert all(o['fields'][k]==o2['fields'][k] for k in o['fields'] if k != FIELD)
    for g,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            gt=refs[g,i][FIELD]
            for j in (False,True):check(g+'_'+('jpeg' if j else 'plain'),down(im,j),gt)
            if gt[0] != 'agreed_readable':continue
            x,y,X,Y=rois[g,r['source_sha256']];box=(x-31,y-1,X,Y+1)
            if g=='live_dev':
                for lang,word in CASES.items():
                    for n in (5,9,10):
                        neg=lang.startswith('negative')
                        check('generated_nonlevel' if neg else 'generated_locale',down(insert(im,box,word+' '+str(n),lang),True),('agreed_hidden',None) if neg else ('agreed_readable',n),lang)
            for n,t in enumerate(NEGATIVE):
                if g=='staged' and n%2:continue
                lang='tw' if '等' in t else 'jp' if 'レ' in t else 'en'
                check('generated_malformed',down(insert(im,box,t,lang),True),('agreed_hidden',None))
    print(json.dumps({'old_dev_staged_and_correlated_generated_only':dict(s),'qualifying_new_sources':0,'trained_on_sources':False},indent=2))
if __name__=='__main__':main()
