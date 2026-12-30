"""Score a frozen screenshot replay against exact agreement of two independent reviewers.

Only aggregate counts and provenance digests are emitted; no source records.
"""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(predpath,ra,rb):
    pred=json.loads(predpath.read_text());a=json.loads(ra.read_text())['rows'];b=json.loads(rb.read_text())['rows']
    def index(rows):
        out={(x['source_sha256'],x['field']):(x['status'],x['value']) for x in rows};assert len(rows)==len(out)==18;return out
    first,second=index(a),index(b);assert set(first)==set(second)
    assert len({k[0] for k in first})==6
    agreed={k:v for k,v in first.items() if second[k]==v}
    result=dict(scope='New static 1280x720 JPEG preview sample, six frames from two creator-described 19.2 December uploads; one own-shop, five carousel/scout/choice screens. Distinct source videos, not six independent matches or confirmed native captures. Two manual agent reviewers froze source-only labels independently before scoring. No clips, audio, source pixels or records distributed. Warm CPU full-frame inference uses decoded images, excludes disk decode. No tuning or model selection on these six. Not a 95% or full-match qualification.',
        example_frames=6,video_groups=2,creator_groups=2,reviewer_agreement_fields=len(agreed),discordant_excluded=len(first)-len(agreed),prediction_freeze_sha256=sha(predpath),reference_freeze_sha256=[sha(ra),sha(rb)],qualified=False,models={})
    for name,run in pred['runs'].items():
        count=Counter();by={f:Counter() for f in ['phase.round_raw','lobby.level','economy.gold']}
        for (h,f),(st,v) in agreed.items():
            p=run['predictions'][h][f]['value'];bucket='correct' if st=='readable' and p==v else 'abstain' if st=='readable' and p is None else 'wrong' if st=='readable' else 'hidden_withheld' if p is None else 'hidden_false_candidate'
            count[bucket]+=1;by[f][bucket]+=1
        result['models'][name]=dict(model_sha256=run['source_hash'],counts=dict(count),by_field={k:dict(v) for k,v in by.items()},timing_ms={k:round(v,3) if isinstance(v,float) else v for k,v in run['latency_ms'].items()})
    print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pred',type=Path);p.add_argument('rater1',type=Path);p.add_argument('rater2',type=Path);a=p.parse_args();run(a.pred,a.rater1,a.rater2)
