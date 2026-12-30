"""Explicit local-only import of existing reviewed Set19 diagnostic metadata.

No media retrieval/copying, no training rights assertions, no public source
row output. Input adapters refuse missing source SHA/dimensions/group or
geometry. Unbound top-k lists cannot manufacture a source/evidence join.
"""
from __future__ import annotations
import argparse,json,re,os
from collections import Counter
from pathlib import Path
from still_builder import Builder,ident,file_sha
from still_contract import require,bbox,safe_value,date_ok
from still_store import build,counters

FIELDS={"gold":"economy.gold","level":"lobby.level","stage":"phase.round_raw",
        "economy.gold":"economy.gold","lobby.level":"lobby.level","phase.round_raw":"phase.round_raw"}
def load_rows(p):
    j=json.loads(Path(p).read_text());return j["rows"] if isinstance(j,dict) and "rows" in j else j
def date(s):
    if isinstance(s,str) and len(s)>=10 and date_ok(s[:10]):return s[:10]
    return None
def box(v):
    return v if type(v) is list and len(v)==4 and all(type(x)==int for x in v) else None
def value(field,v):
    if field in ("economy.gold","lobby.level") and isinstance(v,str) and re.fullmatch(r"[0-9]{1,6}",v):v=int(v)
    return v if safe_value(field,v) else None
def source_locator(r):
    # Metadata pointer only, never fetch. Existing local image path remains
    # private; source URL/page is not a redistribution right.
    return str(r.get("source_static_url") or r.get("source_page") or r.get("source_file") or r.get("local_name") or "private-diagnostic")
class Importer:
    def __init__(self,verify_root=None):
        self.b=Builder(True,"Current Set19 source-bound private diagnostic stills (no timestamps or game identity)")
        self.issues=Counter();self.counts=Counter();self.roster={};self.verify_root=Path(verify_root).resolve() if verify_root else None
        self.descriptors={}
    def catalog(self,p):
        d=json.loads(Path(p).read_text());required=("rows","live_set","game_patch","data_dragon_version")
        require(all(k in d for k in required),"not pinned Set19 catalog metadata")
        patch=self.b.patch(str(d["live_set"]),str(d["game_patch"]))
        rows=[{"kind":"unit","canonical_key":x["canonical_id"],"display_name":x["display_name_en_US"]} for x in d["rows"]]
        _,self.roster=self.b.catalog(patch,file_sha(p),d["data_dragon_version"],d.get("developer_reference","official-metadata"),rows)
        self.counts["catalog_entries"]+=len(rows)
    def descriptor(self,r,staged=False):
        sha=r.get("source_sha256");dims=r.get("source_dimensions") or r.get("dimensions")
        group=r.get("source_group") or r.get("group_id")
        if not isinstance(sha,str) or not isinstance(dims,list) or len(dims)!=2 or not group:
            self.issues["source_missing_sha_dimensions_group"]+=1;return None
        if sha in self.b.by_sha:
            s=self.b.idx["stills"][self.b.by_sha[sha]]
            if [s["width"],s["height"]]!=dims:self.issues["same_sha_dimensions_conflict"]+=1;return None
            # Different external group conventions must not split the same SHA.
            # We keep its first validated local family and flag the alternate
            # grouping for adjudication. Private diagnostic only, no train/test use.
            old=self.b.idx["group_context"][ident("groupctx",s["group_id"])]["group_key"]
            if old!=str(group):
                self.issues["same_sha_alternate_group_requires_adjudication"]+=1
                # Record competing grouping context on exact same source.
                ev=self.b.evidence(s["id"],"source_context",source_locator(r),"Alternate source group declaration recorded; not resolved into independent family: "+str(group))
                self.b.metadata(s["id"],"source_group",ev)
            return s["id"]
        pub=date(r.get("published_date") or r.get("publication_date") or r.get("article_date"))
        patch=r.get("capture_patch_claim") or r.get("patch_claim") or r.get("capture_patch")
        patchnote=str(patch) if patch is not None else None
        patch_status="source_claim_only" if patchnote and patchnote.lower() not in ("unknown","none","unverified") else "unknown"
        scope=str(r.get("scope",""));is_staged=staged or "staged" in scope.lower()
        verified=False
        if self.verify_root:
            name=r.get("source_file") or r.get("local_name")
            # Only opt-in local bytes under explicit root; do not follow
            # outside it or silently assert verification when unavailable.
            path=(self.verify_root/str(name)).resolve()
            if self.verify_root not in path.parents or not path.is_file():self.issues["local_hash_path_unavailable"]+=1
            elif file_sha(path)!=sha:self.issues["local_hash_mismatch"]+=1;return None
            else:verified=True
        s=self.b.still(sha=sha,locator=source_locator(r),group_key=str(group),width=int(dims[0]),height=int(dims[1]),
          image_kind="upgraded_same_source" if r.get("same_underlying_frame") else "static_preview",
          publication=pub,publication_status="source_claim" if pub else "listing_recency_only" if r.get("publication_recency") else "unknown",
          view_role="staged" if is_staged else "unknown",view_status="source_asserted" if is_staged else "unknown",
          patch_status=patch_status,patch_note="Unverified capture patch assertion: "+str(patchnote),group_kind="staged_demo_group" if is_staged else "source_family",
          # preserve opaque creator and video grouping without exposing a personal name outside local DB
          creator_group=ident("creator_group",str(r["creator"])) if r.get("creator") else None,
          video_group=ident("video_group",str(r["video_id"])) if r.get("video_id") else None,
          verified=verified,note="Private diagnostic static preview only; no exact capture date/patch, match identity, training or redistribution claim. Original external partition is not a training assignment.")
        self.descriptors[sha]=r;self.counts["stills_added"]+=1
        return s
    def index(self,p):
        rows=load_rows(p);require(isinstance(rows,list),"index rows")
        for r in rows:self.descriptor(r)
    def _ev(self,s,label,b=None,h=None,visible=False,note="Source-bound reviewed diagnostic ROI."):
        st=self.b.idx["stills"][s];b=box(b)
        if b is not None and not bbox(b,st["width"],st["height"]):self.issues["roi_outside_source"]+=1;return None
        if visible and b is None:self.issues["visible_without_roi"]+=1;return None
        src=self.b.idx["sources"][st["source_id"]]
        return self.b.evidence(s,"visible_pixels" if visible else "geometry_reference" if b else "source_context",
                               src["locator"]+"#"+label,note,b,h if b is not None else None,"recorded_unspecified" if h and b else "not_available")
    def geometry(self,p,staged=False):
        rows=load_rows(p);reviewer=ident("reviewer","geometry-import",file_sha(p))
        for r in rows:
            s=self.descriptor(r,staged)
            if s is None:continue
            for i,z in enumerate(r.get("boxes",[])):
                b=box(z.get("bbox_xyxy_half_open"));h=z.get("rgb_crop_sha256")
                ev=self._ev(s,f"body-{i}",b,h,True,"Manual coarse visible body geometry; no champion recognition or occupancy guarantee.")
                if ev is None:continue
                sub=self.b.subject(s,"unit_body",f"body-{i}")
                self.b.claim(s,sub,"geometry.body","manual_label","known","reviewed_geometry",value=b,reviewer=reviewer,evidence=[ev],note="Reviewed coarse source-pixel body box only.")
                self.b.claim(s,sub,"unit.identity","manual_label","unknown","unknown",reviewer=reviewer,evidence=[ev],note="Body geometry is not direct visible identity evidence.")
                cand=z.get("candidate_identity_human_name") or z.get("identity")
                if isinstance(cand,str) and cand.strip() and cand.lower() not in ("unknown","none","unidentified"):
                    self.b.claim(s,sub,"unit.identity","source_context","ambiguous","source_context",reviewer=reviewer,evidence=[ev],
                                 candidates=[{"value":cand,"score_kind":"rank_only","note":"Contextual name opportunity, not direct visible text or trusted identity."}],
                                 note="Contextual human/source candidate retained separately; no canonical assignment.")
                    self.counts["context_identity_candidates"]+=1
                self.counts["body_boxes"]+=1
    def hud_row(self,s,r,reviewer,outer,tight,outer_sha,tight_sha,raw_vis,raw_value):
        field=FIELDS.get(r.get("field"))
        if not field:self.issues["unknown_hud_field"]+=1;return
        vis=raw_vis is True or raw_vis=="visible"
        sub=self.b.subject(s,"hud_field",field);v=value(field,raw_value) if vis else None
        outer=box(outer);tight=box(tight)
        ev=self._ev(s,field+"-outer",outer,outer_sha,vis and outer is not None,
                    "Independent manual HUD field label ROI; no timeline.")
        if ev is None:return
        evidence=[ev]
        if tight is not None:
            z=self._ev(s,field+"-tight",tight,tight_sha,vis,"Tight reviewed numeric/text crop evidence.")
            if z:evidence.append(z)
        if v is not None and vis and (outer is not None or tight is not None):
            status="known";basis="visible_text"
        else:
            v=None;status="not_visible" if not vis else "unknown";basis="unknown"
        self.b.claim(s,sub,field,"manual_label",status,basis,value=v,reviewer=reviewer,evidence=evidence,
                    note="Independent manual reviewed HUD label; visible-but-unreadable/partial/hidden stays null.")
        self.counts["hud_manual_"+status]+=1
    def hud(self,p):
        rows=load_rows(p);reviewer=ident("reviewer","hud-label-import",file_sha(p))
        for r in rows:
            if "fields" in r and isinstance(r["fields"],list):
                s=self.descriptor(r)
                if s is None:continue
                for f in r["fields"]:
                    self.hud_row(s,f,reviewer,f.get("outer_roi_xyxy"),f.get("tight_numeric_roi_xyxy"),f.get("outer_roi_rgb_sha256"),f.get("tight_roi_rgb_sha256"),f.get("visible"),f.get("value"))
            else:
                s=self.b.by_sha.get(r.get("source_sha256"))
                if not s:self.issues["hud_no_exact_source_descriptor"]+=1;continue
                self.hud_row(s,r,reviewer,r.get("outer_roi_xyxy"),r.get("tight_roi_xyxy"),r.get("outer_roi_rgb_raw_sha256"),r.get("tight_roi_rgb_raw_sha256"),r.get("manual_visibility"),r.get("manual_ground_truth"))
    def hud_predictions(self,p):
        d=json.loads(Path(p).read_text());require(isinstance(d.get("runs"),dict),"unrecognized HUD predictions")
        for name,run in d["runs"].items():
            # Hash exact model+profile artifact metadata plus run identity, not raw pixels.
            cfg=hashlib_sha([d.get("predictor_sha256"),d.get("profile_sha256"),d.get("source_split_sha256"),name])
            rid=self.b.run("original-hud-candidate-replay",str(name),cfg)
            for sha,row in run["predictions"].items():
                s=self.b.by_sha.get(sha)
                if not s:self.issues["prediction_no_exact_source_descriptor"]+=1;continue
                for rawfield,o in row["fields"].items():
                    field=FIELDS.get(rawfield)
                    if not field:continue
                    if o.get("accepted_game_state"):self.issues["prediction_claimed_game_state_refused"]+=1;continue
                    v=value(field,o.get("value"));roi=box(o.get("roi"))
                    if v is not None and roi is None:self.issues["prediction_value_without_roi"]+=1;v=None
                    ev=self._ev(s,field+"-prediction-"+str(name),roi,None,v is not None,"Original machine review candidate; no empirical score probability.")
                    if ev is None:continue
                    sub=self.b.subject(s,"hud_field",field)
                    self.b.claim(s,sub,field,"machine_prediction","ambiguous" if v is not None else "unknown","machine_only",run=rid,evidence=[ev],
                       candidates=[{"value":v,"score_kind":"rank_only","note":"Original typed OCR candidate, no score calibration."}] if v is not None else [],
                       note="Frozen machine prediction separate from independent manual label. Player-time availability unknown.")
                    self.counts["hud_machine_candidates" if v is not None else "hud_machine_abstentions"]+=1
    def items(self,p):
        rid=self.b.run("item-diagnostic-candidate-import","recorded",file_sha(p))
        for i,r in enumerate(json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()):
            s=self.b.by_sha.get(r.get("source_sha256"))
            if not s:self.issues["item_no_exact_source_descriptor"]+=1;continue
            hint=box(r.get("hint_xyxy"));ev=self._ev(s,f"item-hint-{i}",hint,None,False,"Manual item-like hint or distractor geometry; occupancy and holder unverified.")
            if ev is None:continue
            sub=self.b.subject(s,"item_slot",f"item-hint-{i}")
            self.b.claim(s,sub,"slot.occupied","manual_label","unknown","unknown",reviewer=ident("reviewer","item-hint"),evidence=[ev],note="Visible item-like context is not confirmed equipped slot, complete occupancy, holder or catalog ID.")
            learned=r.get("learned",{});state=learned.get("proposed_state");candidate=True if state=="occupied" else False if state=="empty" else None
            pred_box=box(learned.get("candidate_bbox_xyxy"));pev=self._ev(s,f"item-pred-{i}",pred_box,None,pred_box is not None,"Machine item candidate box; no trusted holder or catalog identity.")
            if pev is None:continue
            if pred_box:
                self.b.claim(s,sub,"geometry.item_slot","machine_prediction","ambiguous","machine_only",run=rid,evidence=[pev],candidates=[{"value":pred_box,"score_kind":"rank_only"}],note="Geometry candidate only.")
            self.b.claim(s,sub,"slot.occupied","machine_prediction","ambiguous" if candidate is not None else "unknown","machine_only",run=rid,evidence=[pev],
                candidates=[{"value":candidate,"score_kind":"rank_only"}] if candidate is not None else [],note="Proposed occupancy only, synthetic score not calibrated for real pixels.")
            self.b.claim(s,sub,"item.identity","machine_prediction","unknown","machine_only",run=rid,evidence=[pev],note="No admitted catalog identity.")
            self.counts["item_hints"]+=1
    def identity_sidecar(self,p):
        # Explicit source-bound rows only. Existing bare ranked lists without
        # source/ROI/subject links cannot be imported by guessing correspondence.
        rows=[json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]
        rid=self.b.run("source-bound-identity-topk","recorded",file_sha(p))
        for i,r in enumerate(rows):
            required={"source_sha256","subject_label","field","bbox_xyxy_px","candidates"}
            if not isinstance(r,dict) or not required<=set(r):self.issues["unbound_identity_row_refused"]+=1;continue
            s=self.b.by_sha.get(r["source_sha256"]);field=r["field"]
            if not s or field not in ("unit.identity","shop.identity","item.identity"):self.issues["identity_no_exact_source_or_field"]+=1;continue
            kind={"unit.identity":"unit_body","shop.identity":"shop_slot","item.identity":"item_slot"}[field]
            ev=self._ev(s,f"identity-{i}",r["bbox_xyxy_px"],r.get("roi_sha256"),True,"Source-bound top-k reference candidates, no admission.")
            if ev is None:continue
            sub=self.b.subject(s,kind,str(r["subject_label"]));candidates=[]
            for z in r["candidates"]:
                key=z.get("canonical_key");raw=z.get("raw_score")
                if not isinstance(key,str) or not safe_value(field,key):continue
                entry=self.roster.get(key)
                candidates.append({"value":key,"catalog_entry_id":entry,"score_kind":z.get("score_kind","raw_score") if type(raw) in (float,int) else "rank_only","raw_score":raw if type(raw) in (float,int) else None})
            self.b.claim(s,sub,field,"machine_prediction","ambiguous" if candidates else "unknown","machine_only",run=rid,evidence=[ev],candidates=candidates,
                note="Current official reference compatibility is not a trusted identity or exact capture patch.")
            self.counts["identity_topk_rows"]+=1
def hashlib_sha(v):
    import hashlib
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--private-local",action="store_true")
    for n in ("index","official-index","geometry","official-geometry","hud","hud-predictions","items","identity-sidecar"):p.add_argument("--"+n,type=Path,action="append",default=[])
    p.add_argument("--catalog",type=Path);p.add_argument("--verify-bytes-root",type=Path);p.add_argument("--out-release",type=Path,required=True);p.add_argument("--out-db",type=Path,required=True)
    p.add_argument("--out-aggregate",type=Path);a=p.parse_args()
    require(a.private_local,"explicit --private-local required")
    i=Importer(a.verify_bytes_root)
    if a.catalog:i.catalog(a.catalog)
    for f in a.index:i.index(f)
    for f in a.official_index:
        for r in load_rows(f):i.descriptor(r,True)
    for f in a.geometry:i.geometry(f)
    for f in a.official_geometry:i.geometry(f,True)
    for f in a.hud:i.hud(f)
    for f in a.hud_predictions:i.hud_predictions(f)
    for f in a.items:i.items(f)
    for f in a.identity_sidecar:i.identity_sidecar(f)
    d=i.b.finish();require(not a.out_release.exists() and not a.out_db.exists(),"refuse overwrite")
    with a.out_release.open("x") as f:f.write(json.dumps(d,indent=2)+"\n")
    os.chmod(a.out_release,0o600);result=build(d,a.out_db,True)
    aggregate={"scope":"Private local diagnostic metadata import aggregate only; no source rows/media exported.", "import_counts":dict(i.counts),"blocked_or_conflicting":dict(i.issues),
               "release":counters(d),"database_sha256":result["database_sha256"]}
    if a.out_aggregate:
        with a.out_aggregate.open("x") as f:f.write(json.dumps(aggregate,indent=2)+"\n")
    print(json.dumps({k:aggregate[k] for k in ("scope","import_counts","blocked_or_conflicting","database_sha256")},indent=2))
if __name__=="__main__":main()
