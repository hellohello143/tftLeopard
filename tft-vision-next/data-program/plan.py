"""Rebuild and validate prospective data-program targets; no collection, network or dependencies."""
import json
from pathlib import Path
N=(50,250,1000)
M={
"role":{"train":[30,175,700],"dev":[8,25,100],"sealed_iid":[7,25,100],"sealed_forward":[5,25,100]},
"patch":{"anchor_A":[35,100,300],"immediately_before_A":[10,50,150],"before_A_minus_1_same_set":[0,40,150],"other_named_patch_same_set":[0,35,180],"prior_set_challenge":[0,0,120],"sealed_unseen_forward_builds":[5,25,100]},
"self_report_skill":{"iron_to_gold":[15,70,280],"platinum_to_diamond":[17,85,340],"master_plus":[8,45,180],"unranked_or_undisclosed":[10,50,200]},
"ui_locale":{"en":[24,100,350],"ko":[6,35,150],"zh_Hans":[6,35,150],"fr":[4,20,80],"de":[3,15,70],"es":[4,20,90],"ja":[2,15,70],"other_specified":[1,10,40]},
"capture_device":{"windows_desktop":[36,166,640],"macOS_desktop":[4,24,100],"iOS_iPadOS":[5,30,130],"Android":[5,30,130]},
"source_short_edge_px":{"below_900":[6,30,100],"900_to_1079":[6,30,120],"1080_to_1439":[28,130,530],"at_least_1440":[10,60,250]},
"primary_layout":{"desktop_default_clean":[28,125,480],"desktop_altered_HUD_or_aspect":[8,40,170],"desktop_permitted_overlay":[4,25,90],"mobile_phone":[7,44,195],"mobile_tablet":[3,16,65]},
"arena_theme":{"base_default":[20,85,300],"cosmetic_low_effects":[17,90,350],"cosmetic_heavy_or_reactive":[10,60,280],"unresolved":[3,15,70]},
"entry_sampling":{"consecutive_games":[35,175,700],"coverage_targeted":[15,75,300]},
"annotation_depth":{"standard":[35,190,780],"rich":[15,60,220]},
# Additional windows sampled within already admitted games, NOT game counts.
}
# Per 100 sampled training windows (each <=12s; one primary reason per window)
W={"uniform_in_time":25,"high_action_items":20,"shop_or_economy":12,"unit_or_hex_change":10,"visibility_loss_or_POV":10,"hard_negative":10,"rare_patch_mechanic":8,"uncertainty_or_disagreement":5}
# Counts of fully double-coded games, including all evaluation and development.
D=[25,95,360]
def build():
 out={}
 for i,n in enumerate(N):
  quotas={k:{kk:vv[i] for kk,vv in val.items()} for k,val in M.items()}
  assert all(sum(q.values())==n for q in quotas.values())
  assert all(v[i]>=(v[i-1] if i else 0) for q in M.values() for v in q.values())
  assert sum(W.values())==100
  assert sum(quotas["primary_layout"][k] for k in ["mobile_phone","mobile_tablet"])==sum(quotas["capture_device"][k] for k in ["iOS_iPadOS","Android"])
  assert quotas["patch"]["sealed_unseen_forward_builds"]==quotas["role"]["sealed_forward"]
  # All dev/test double coded. Select extra rich/standard training cases in whole games.
  double=D[i]; dr=[8,26,85][i]; ds=double-dr
  standard=quotas["annotation_depth"]["standard"]; rich=n-standard
  assert 0<=ds<=standard and 0<=dr<=rich and double>=n-quotas['role']['train']
  primary=(standard*90+rich*240)/60
  independent=(ds*90+dr*240)/60
  adjudication=(ds*25+dr*60)/60
  ingest_qc=n*15/60
  labor=primary+independent+adjudication+ingest_qc
  dur=35; original_GB_game=8*60*dur/8000 # Mbps*seconds/8000=GB
  proxy_GB_game=2*60*dur/8000
  hot=n*(original_GB_game+proxy_GB_game+0.30)
  out[str(n)]={"status":"uncollected_targets","marginal_game_quotas":quotas,"new_games_this_stage":n-(N[i-1] if i else 0),"min_creator_groups":[15,50,150][i],"minimum_creator_groups_by_role":dict(zip(quotas["role"],[[7,3,3,2],[30,7,7,6],[90,20,20,20]][i])),"max_games_per_creator":[6,12,20][i],"double_coded":{"standard":ds,"rich":dr},"budget_assumptions_and_results":{"source_hours":round(n*dur/60,2),"hours":{"primary":round(primary,2),"independent":round(independent,2),"adjudication":round(adjudication,2),"ingest_and_qc":round(ingest_qc,2),"total":round(labor,2)},"staff_weeks_at_30_productive_hours":round(labor/30,2),"cost_at_30_USD_per_person_hour":round(30*labor,2),"primary_raw_GB_8Mbps":round(n*original_GB_game,2),"proxy_GB_2Mbps":round(n*proxy_GB_game,2),"derived_crops_and_labels_allowance_GB":round(n*0.30,2),"one_working_copy_GB":round(hot,2),"working_plus_one_full_backup_GB":round(2*hot,2),"working_plus_backup_GB_if_raw_4_or_16Mbps":[round(2*(hot+n*(b-8)*dur*60/8000),2) for b in [4,16]]}}
 return {"plan_version":"1.0","mode":"prospective; no enrollments, spend, or new labels","marginals_not_cartesian":True,"units":"decimal GB, Mbps, USD; cumulative distinct completed matches","assumptions":{"minutes_per_game":35,"raw_mbps":8,"proxy_mbps":2,"standard_label_minutes":90,"rich_label_minutes":240,"standard_double_adjudication_minutes":25,"rich_double_adjudication_minutes":60,"intake_qc_minutes_per_game":15,"capture_hours_not_labor":True,"costs_exclude":"recruitment, legal review, annotation tooling, storage service charges, training, QA rework, overhead"},"stages":out,"train_window_allocation_per_100":W,"after_1000":{"increment_size_games":250,"split":{"train":175,"dev":25,"sealed_iid":25,"sealed_forward":25},"planning_rule":"retain frozen families; recompute deficit marginals relative to target population; publish deficits before changing targets; do not train on sealed patch builds; continue event acquisition until power and slice gates pass"}}
if __name__=="__main__":
 p=Path(__file__).with_name("cohort-budget.json");p.write_text(json.dumps(build(),indent=2)+"\n");print(p)
