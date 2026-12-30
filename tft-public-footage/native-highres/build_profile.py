"""Source-group dev-only geometry catalog (no preview pixel training, no values, no heldout)."""
import json,hashlib,pathlib
P=pathlib.Path(__file__).resolve().parent;W=P.parent.parent;q=W/'tft-vnext-train/modern-hud-qa/private/highres-dev-geometry-only.json';m=json.loads(q.read_text());rows=m['rows'];assert len(rows)==27 and all(r['partition'] in {'dev','development'} for r in rows)
def norm(b,v):
 l,t,R,B=v;return [round((b[0]-l)/(R-l),8),round((b[1]-t)/(B-t),8),round((b[2]-l)/(R-l),8),round((b[3]-t)/(B-t),8)]
def geom(r):return {'tight':norm(r['tight_roi_xyxy'],r['active_gameplay_rect_approx']),'outer':norm(r['outer_roi_xyxy'],r['active_gameplay_rect_approx'])}
stage=[];by={}
for r in rows:
 if r['tight_roi_xyxy'] is None:continue
 if r['field']=='phase.round_raw':
  x=geom(r)
  if x not in stage:stage.append(x)
 else:by.setdefault(r['local_name'],{})[r['field']]=geom(r)
pairs=[x for x in by.values() if set(x)=={'lobby.level','economy.gold'}]
p={'profile_id':'global-1280x720-dev-geometry-r1','geometry_source_sha256':hashlib.sha256(q.read_bytes()).hexdigest(),'scope':'private 9 source-group development geometry-only records; no numeric labels, no heldout identities/values; no fitting image pixels','viewport':'1280x720 exact full active viewport, no letterbox; other shapes withheld unless separately reviewed','stage_hypotheses':stage,'level_gold_paired_hypotheses':pairs,'profile_stage_policy':'candidate region proximity to frozen historical masked stage anchor; two frozen independent readback agreement; no confirmed stage state','bottom_policy':'heuristic shop structural gate + unique agreement of level and gold paired candidates; unknown/HUD hidden withheld. No source-provided mode permitted at runtime. Historical scene model used as supportive diagnostic, never sole authority','gold_policy':'full string 0..9999, optional single proper thousands comma accepted by native PP-OCR grammar only; 4-digit value must have two exact agreeing PP views, no partial/truncated acceptance, never infer extra digits. Fixed expanded numeric ROI width for up to 4-digit glyphs. Small values require agreement with sequence or original full PP pair. Do not fit heldout.'};d=P/'private/highres-profile.json';d.write_text(json.dumps(p,indent=2)+'\n');print('profile SHA',hashlib.sha256(d.read_bytes()).hexdigest(),len(stage),len(pairs))
