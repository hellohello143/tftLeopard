"""Aggregate sibling-reported synthetic evaluations with explicit non-comparable generators."""
from common import *
from pathlib import Path
HERE=Path(__file__).resolve().parent;root=HERE.parent
items=[]
def row(name,source,details,v,h,c,w,hidden,a):
 require(c+w+a==v,'visible denominator mismatch')
 require(0<=hidden<=h,'hidden count mismatch')
 items.append(dict(name=name,source=str(source.relative_to(root)),source_sha256=digest(source),details=details,total=v+h,visible=v,hidden=h,correct=c,wrong_visible=w,abstained_visible=a,hidden_false_accepts=hidden,precision_including_hidden=c/(c+w+hidden) if c+w+hidden else None,visible_correct_coverage=c/v if v else None))
def sequence(p,name):
 d=read(p);z=d.get('heldout_font_test',d.get('heldout_mixed_noto_font_test'));row(name,p,'sibling-reported heldout-font generated sequence crops',z['visible'],z['negative'],z['accepted_correct'],z['accepted_wrong'],z['false_assertion_negative'],z['abstained_visible'])
def glyph(p,name):
 for field,z in read(p)['sequence_holdout'].items():
  row(name+' / '+field,p,'sibling-reported generated sequence holdout',z['visible'],z['hidden'],z['correct'],z['wrong_visible'],z['false_unknown'],z['visible']-z['correct']-z['wrong_visible'])
def pp(p,name):
 z=read(p)['independent_generated_test']['overall'];row(name,p,'parent-reported independent generated target/negative crops; fixed synthetic-selected gate',z['visible'],z['hidden'],z['correct'],z['wrong'],z['hidden_false_accept'],z['abstained'])
for kind in ('stage','numeric'):
 p=root/'sequence-ocr'/f'{kind}-metrics.json'
 if p.exists():sequence(p,'sequence broad '+kind)
 p=root/'sequence-ocr/tiny-variant'/f'{kind}-metrics.json'
 if p.exists():sequence(p,'sequence tiny '+kind)
for cfg,label,key in [('strict-calibration.json','sequence broad strict','heldout_font_comparison'),('strict-tiny-calibration.json','sequence tiny strict','heldout_comparison')]:
 p=root/'sequence-ocr'/cfg
 if p.exists():
  d=read(p)
  for kind in ('stage','numeric'):
   z=d[kind][key]
   row(label+' '+kind,p,'sibling-reported stricter synthetic calibration, heldout test on same generator/font split as respective baseline',z['visible'],z['negative'],z['accepted_correct'],z['accepted_wrong'],z['false_assertion_negative'],z['abstained_visible'])
p=root/'sequence-ocr/gold-variant/gold-metrics.json'
if p.exists():
 for cohort in ('gold_focus_heldout_font_test','fresh_original_mixed_renderer_heldout_font_test'):
  for name,z in read(p)[cohort].items():
   row('gold-specific / '+cohort+' / '+name,p,'sibling-reported generated gold-specific comparison; cohort renderer differs; not full stage/level hybrid',z['visible'],z['negative'],z['accepted_correct'],z['accepted_wrong'],z['false_assertion_negative'],z['abstained_visible'])
for d in ('glyph-model','glyph-model-v2','glyph-retrieval'):
 p=root/d/'synthetic-metrics.json'
 if p.exists():glyph(p,d)
p=root/'pretrained-ocr/metrics.json'
if p.exists():pp(p,'PP-OCRv6 tiny 0.90')
p=root/'pretrained-ocr/medium-metrics.json'
if p.exists():pp(p,'PP-OCRv6 medium 0.50')
p=root/'pretrained-ocr/fusion-metrics.json'
if p.exists():
 fusion=read(p)
 for k,z in fusion['test'].items():
  row('fresh generated fusion / '+k,p,'parent-reported independent generated fixed-crop stress test; shared 600 test examples, 464 visible + 136 hidden',z['visible'],z['hidden'],z['correct'],z['wrong'],z['false_accept_hidden'],z['abstain_visible'])
p=HERE/'strict-fusion-stress.json'
if p.exists():
 for k,z in read(p)['overall'].items():
  # This result is independently replayed by benchmark lane on same root cohort.
  v,h,c,w,hidden,a=z['visible'],z['hidden'],z['correct'],z['wrong'],z['false_accept_hidden'],z['abstain_visible']
  require(c+w+a==v,'strict fusion denominator mismatch')
  items.append(dict(name='replayed strict fusion / '+k,source='benchmark/strict-fusion-stress.json',source_sha256=digest(p),details='same root generated 600 crops; post-hoc strict variant comparison, baseline parity independently checked',total=v+h,visible=v,hidden=h,correct=c,wrong_visible=w,abstained_visible=a,hidden_false_accepts=hidden,precision_including_hidden=c/(c+w+hidden) if c+w+hidden else None,visible_correct_coverage=c/v if v else None))
dump(HERE/'synthetic-summary.json',dict(scope='Sibling-reported synthetic tests and one explicitly labeled independent replay; raw count audit; different generator domains must not be ranked against each other or equated with real footage.',models=items))
lines=['# Synthetic metrics (separate from historical screenshot diagnosis)','','Source metrics reported by their responsible agents, plus the explicitly labelled replay of the 600-case root-generated stress cohort. This script independently audits visible/hidden count arithmetic and hashes reports. Different synthetic generators, label mixes, seeds, fonts and background distributions are not directly comparable. Never describe these percentages as real TFT model accuracy.','','| Model / slice | Correct / visible | Wrong visible | Abstained visible | Hidden false accepts / hidden | Precision including hidden |','|---|---:|---:|---:|---:|---:|']
for z in items:
 v=z['precision_including_hidden'];lines.append(f"| {z['name']} | {z['correct']} / {z['visible']} | {z['wrong_visible']} | {z['abstained_visible']} | {z['hidden_false_accepts']} / {z['hidden']} | {'N/A' if v is None else f'{v:.2%}'} |")
(HERE/'SYNTHETIC.md').write_text('\n'.join(lines)+'\n')
