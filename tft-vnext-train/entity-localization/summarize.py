"""Compact comparison of frozen hypotheses; does not select a model."""
import json
from pathlib import Path
P=Path(__file__).resolve().parent
def main():
    b1=json.loads((P/'benchmark.json').read_text())
    b2=json.loads((P/'v2/benchmark.json').read_text())
    f1=json.loads((P/'fresh_domain_benchmark.json').read_text())
    f2=json.loads((P/'v2/fresh_domain_benchmark.json').read_text())
    result={'selection_policy':'none; historical diagnostic is not a blind promotion gate','rows':[]}
    rows=['| Split | Body refs | Method | IoU.50 matches | Precision | Recall | F1 |','|---|---:|---|---:|---:|---:|---:|']
    for s in ('synthetic_iid','synthetic_shift','historical_dev_diagnostic','historical_unused_diagnostic','historical_combined','fresh_randomized_domain'):
        a,b=(f1,f2) if s=='fresh_randomized_domain' else (b1[s],b2[s])
        assert a['body_reference_count']==b['body_reference_count']
        assert a['baseline']['body']==b['baseline']['body'], 'fixed baseline changed unexpectedly'
        candidates=(('baseline',a['baseline']),('v1 synthetic learned',a['learned']),('v2 domain learned',b['learned']),('v2 learned marker + heuristic body',b['hybrid_learned_gate_heuristic_box']),('v2 heuristic marker + learned body',b['hybrid_heuristic_gate_learned_box']))
        for name,x in candidates:
            r=x['body']['0.5']; result['rows'].append({'split':s,'method':name,'body_refs':a['body_reference_count'],**r})
            fmt=lambda v:'n/a' if v is None else f'{v:.3f}'
            rows.append(f'| {s} | {a["body_reference_count"]} | {name} | {r["tp"]} | {fmt(r["precision"])} | {fmt(r["recall"])} | {fmt(r["f1"])} |')
    (P/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    (P/'COMPARISON.md').write_text('# Frozen hypothesis comparison\n\nNo champion recognition, occupancy, actual health or modern game accuracy is measured. Synthetic and fixed legacy diagnostics are separate, historical body boxes only; V2 developed after V1 results, so historical data is not a blind V2 test. No model selection or threshold optimization used historical labels.\n\n'+'\n'.join(rows)+'\n')
if __name__=='__main__':main()
