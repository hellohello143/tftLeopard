"""Source-local still-image sidecar to Atlas 1.0.0. No games or clocks.

Reuses Atlas source/run/patch/split shapes and status vocabulary. It is not a
replacement for the match-time store: screenshots have no manufactured game,
round, timestamp, POV availability or timeline. All claims retrospective.
"""
from __future__ import annotations
import sys,json,math,re,datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent
for parent in HERE.parents:
    options=(parent/"tft-intelligence/workstreams/schema",parent/"workstreams/schema")
    match=next((x for x in options if (x/"contract.py").is_file() and (x/"checks.py").is_file()),None)
    if match:
        sys.path.insert(0,str(match));break
else:raise RuntimeError("Atlas schema package not found")
from contract import TABLES as ATLAS_TABLES,ID,HASH,TEXT,BOOL,STATUS,STAGE,maybe,enum,num,obj
from checks import scalar,require,Invalid
VERSION="atlas-still-evidence/1.0.0"
DATE={"type":"string","pattern":r"^\d{4}-\d{2}-\d{2}$"}
BOX={"type":"array","minItems":4,"maxItems":4,"items":num(0,integer=True)}
NORM={"type":"array","minItems":4,"maxItems":4,"items":num(0,1)}
VALUE={}
ORIGIN=("manual_label","machine_prediction","source_context","adjudicated_label")
GEOMETRY={"geometry.board","geometry.bench","geometry.body","geometry.item_slot","geometry.shop_slot","geometry.viewport"}
IDENTITY={"unit.identity","item.identity","shop.identity"}
FIELDS=GEOMETRY|IDENTITY|{"phase.round_raw","lobby.level","economy.gold","slot.occupied","slot.visibility","hud.text_raw","item.holder_relation"}
TABLES={k:ATLAS_TABLES[k] for k in ("sources","runs","split_groups","patches")}
TABLES.update({
 "source_policy":dict(id=ID,source_id=ID,scope=enum("generated_original","private_diagnostic_metadata_only","private_local_analysis"),hash_status=enum("generated_verified","recorded_not_rechecked","verified_local_bytes"),training_allowed=BOOL,redistribute_allowed=BOOL,media_embedded=BOOL,note=TEXT),
 "group_context":dict(id=ID,group_id=ID,kind=enum("creator_group","video_group","source_family","staged_demo_group","duplicate_or_resize_group","unknown_group"),group_key=TEXT,creator_group=maybe(TEXT),video_group=maybe(TEXT),assertion=TEXT),
 "stills":dict(id=ID,source_id=ID,group_id=ID,width=num(1,integer=True),height=num(1,integer=True),viewport_xyxy_px=maybe(BOX),
               image_kind=enum("generated_fixture","static_preview","upgraded_same_source","native_capture_verified","unknown"),
               view_role=enum("own","scout","observer","staged","unknown"),
               view_status=enum("verified_visible_context","source_asserted","unknown"),
               publication_date=maybe(DATE),publication_status=enum("verified_publication","source_claim","listing_recency_only","unknown","not_applicable"),
               capture_date_start=maybe(DATE),capture_date_end=maybe(DATE),capture_status=enum("verified_exact_date","bounded_estimate","unknown","not_applicable"),
               patch_id=maybe(ID),patch_status=enum("verified_exact_capture","source_claim_only","context_compatible","unknown","not_applicable"),
               temporal_scope=enum("still_only"),access=enum("retrospective"),note=TEXT),
 "evidence":dict(id=ID,still_id=ID,source_id=ID,kind=enum("visible_pixels","source_context","review_note","geometry_reference"),
                  bbox_xyxy_px=maybe(BOX),bbox_norm=maybe(NORM),roi_sha256=maybe(HASH),hash_basis=enum("raw_rgb","dimension_prefixed_rgb","recorded_unspecified","generated_signal","not_available"),
                  pointer=TEXT,note=TEXT),
 "metadata_links":dict(id=ID,still_id=ID,evidence_id=ID,kind=enum("publication_date","capture_date","patch_context","view_role","viewport","resolution","source_group")),
 "subjects":dict(id=ID,still_id=ID,kind=enum("screen","hud_field","board_region","bench_region","unit_body","item_slot","shop_slot","overlay","other"),parent_subject_id=maybe(ID),local_label=TEXT),
 "catalogs":dict(id=ID,patch_id=ID,source_id=ID,version=TEXT,manifest_sha256=HASH,metadata_only=BOOL,note=TEXT),
 "catalog_entries":dict(id=ID,catalog_id=ID,kind=enum("unit","item"),canonical_key=TEXT,display_name=TEXT),
 "claims":dict(id=ID,still_id=ID,subject_id=ID,field=enum(*sorted(FIELDS)),origin=enum(*ORIGIN),status=enum(*STATUS),basis=enum("visible_pixels","visible_text","reviewed_geometry","reviewed_icon","source_context","machine_only","unknown"),
               value=VALUE,catalog_entry_id=maybe(ID),reviewer_key=maybe(ID),run_id=maybe(ID),confidence=maybe(num(0,1)),access=enum("retrospective"),note=TEXT),
 "candidates":dict(id=ID,claim_id=ID,rank=num(1,integer=True),value=VALUE,catalog_entry_id=maybe(ID),score_kind=enum("raw_score","similarity","distance","rank_only"),raw_score=maybe(num()),probability=maybe(num(0,1)),note=TEXT),
 "claim_evidence":dict(id=ID,claim_id=ID,evidence_id=ID),
 "claim_relations":dict(id=ID,left_claim_id=ID,right_claim_id=ID,relation=enum("conflicts","corroborates","supersedes"),reason=TEXT)
})
REF={
 "source_policy":{"source_id":"sources"},"group_context":{"group_id":"split_groups"},"stills":{"source_id":"sources","group_id":"split_groups","patch_id":"patches"},
 "evidence":{"still_id":"stills","source_id":"sources"},"metadata_links":{"still_id":"stills","evidence_id":"evidence"},
 "subjects":{"still_id":"stills","parent_subject_id":"subjects"},"catalogs":{"patch_id":"patches","source_id":"sources"},"catalog_entries":{"catalog_id":"catalogs"},
 "claims":{"still_id":"stills","subject_id":"subjects","catalog_entry_id":"catalog_entries","run_id":"runs"},"candidates":{"claim_id":"claims","catalog_entry_id":"catalog_entries"},
 "claim_evidence":{"claim_id":"claims","evidence_id":"evidence"},"claim_relations":{"left_claim_id":"claims","right_claim_id":"claims"}
}
def canon(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def schema():
    defs={k:obj(v) for k,v in TABLES.items()}
    return {"$schema":"https://json-schema.org/draft/2020-12/schema","title":"Atlas source-local screenshot evidence (no temporal model)",
            **obj({"schema_version":{"const":VERSION},"release_id":ID,"description":TEXT,"scope":enum("generated_fixture_only","private_diagnostic_only"),**{k:{"type":"array","items":{"$ref":"#/$defs/"+k}} for k in TABLES}}),"$defs":defs}
def ddl():
    lines=["PRAGMA foreign_keys=ON;","CREATE TABLE release_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);"]
    for table,fields in TABLES.items():
        cols=[]
        for k,s in fields.items():
            primitive=s.get("anyOf",[s])[0].get("type");typ={"integer":"INTEGER","number":"REAL","boolean":"INTEGER"}.get(primitive,"TEXT")
            col=f'"{k}" {typ}'
            if k=="id":col+=" PRIMARY KEY NOT NULL"
            elif "anyOf" not in s and k!="value":col+=" NOT NULL"
            if k in REF.get(table,{}):col+=f' REFERENCES "{REF[table][k]}"(id)'
            cols.append(col)
        lines.append(f'CREATE TABLE "{table}"('+','.join(cols)+');')
    lines.extend(["CREATE UNIQUE INDEX source_policy_source ON source_policy(source_id);","CREATE UNIQUE INDEX group_context_group ON group_context(group_id);",
                  "CREATE UNIQUE INDEX claim_rank ON candidates(claim_id,rank);","CREATE UNIQUE INDEX claim_link ON claim_evidence(claim_id,evidence_id);",
                  "CREATE INDEX claims_by_field ON claims(field,origin,status);","CREATE INDEX claims_by_still ON claims(still_id,subject_id);","CREATE INDEX stills_by_group ON stills(group_id);"])
    return "\n".join(lines)+"\n"
def bbox(box,w,h):
    return type(box) is list and len(box)==4 and all(type(x)==int for x in box) and 0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h
def norm(box,w,h):return [box[0]/w,box[1]/h,box[2]/w,box[3]/h]
def date_ok(s):
    try:return datetime.date.fromisoformat(s).isoformat()==s
    except (TypeError,ValueError):return False
def safe_value(field,value):
    if field in GEOMETRY:return type(value) is list and len(value)==4 and all(type(x)==int and x>=0 for x in value)
    if field=="phase.round_raw":return type(value) is str and re.fullmatch(r"[1-9][0-9]?-[1-9][0-9]?",value) is not None
    if field=="lobby.level":return type(value) is int and 1<=value<=30
    if field=="economy.gold":return type(value) is int and 0<=value<=100000
    if field in ("slot.occupied","slot.visibility"):return type(value) is bool
    if field in IDENTITY:return type(value) is str and 1<=len(value)<=256
    if field in ("item.holder_relation","hud.text_raw"):return type(value) is str and 1<=len(value)<=512
    return False
def validate(release):
    require(type(release) is dict and set(release)==set(TABLES)|{"schema_version","release_id","description","scope"},"unexpected keys (no timeline, match or event fields)")
    require(release["schema_version"]==VERSION and release["scope"] in ("generated_fixture_only","private_diagnostic_only"),"release scope")
    scalar(release["release_id"],ID,"release id");scalar(release["description"],TEXT,"description");canon(release)
    cls="synthetic" if release["scope"]=="generated_fixture_only" else "real";idx={}
    for t,fs in TABLES.items():
        require(type(release[t]) is list,t+" rows missing");idx[t]={}
        for n,r in enumerate(release[t]):
            p=f"{t}[{n}]";require(type(r) is dict and set(r)==set(fs),p+" unexpected keys")
            for k,s in fs.items():
                scalar(r[k],s,p+"."+k)
                if isinstance(r[k],str):require(len(r[k])<=8192,p+" oversized text")
            require(r["id"] not in idx[t],p+" duplicate");idx[t][r["id"]]=r
    for t,refs in REF.items():
        for r in release[t]:
            for k,target in refs.items():require(r[k] is None or r[k] in idx[target],f"{t}.{k} broken ref")
    def unique(t,keys):
        require(len({tuple(r[k] for k in keys) for r in release[t]})==len(release[t]),t+" duplicate "+str(keys))
    for t,keys in (("source_policy",("source_id",)),("group_context",("group_id",)),("claim_evidence",("claim_id","evidence_id")),("candidates",("claim_id","rank")),("catalog_entries",("catalog_id","kind","canonical_key"))):unique(t,keys)
    policies={r["source_id"]:r for r in release["source_policy"]};groups={r["group_id"]:r for r in release["group_context"]}
    require(set(policies)==set(idx["sources"]) and set(groups)==set(idx["split_groups"]),"missing source/group policies")
    for src in release["sources"]:
        require(src["dataset_class"]==cls and src["kind"] in ("image","fixture","catalog","manual"),"source partition or type mismatch")
        p=policies[src["id"]]
        require(not p["media_embedded"] and not p["training_allowed"] and not p["redistribute_allowed"],"still sidecar does not grant train/media distribution rights")
        require((p["scope"]=="generated_original")== (cls=="synthetic"),"source scope/partition mismatch")
        if cls=="real":require(p["hash_status"]!="generated_verified","real source cannot marked generated")
    # A byte-identical source cannot bridge group/split fences, even if a
    # second importer assigns a different locator or source ID.
    hash_groups={};meta={}
    for m in release["metadata_links"]:
        e=idx["evidence"][m["evidence_id"]];require(e["still_id"]==m["still_id"],"cross-still metadata evidence")
        meta.setdefault(m["still_id"],set()).add(m["kind"])
    for s in release["stills"]:
        src=idx["sources"][s["source_id"]];require(src["kind"] in ("image","fixture"),"still source must be image")
        require(s["viewport_xyxy_px"] is None or bbox(s["viewport_xyxy_px"],s["width"],s["height"]),"invalid viewport")
        gg=hash_groups.setdefault(src["sha256"],s["group_id"]);require(gg==s["group_id"],"same source hash split across families")
        kinds=meta.get(s["id"],set());require({"resolution","source_group"}<=kinds,"missing source metadata evidence")
        if s["viewport_xyxy_px"] is not None:require("viewport" in kinds,"viewport evidence missing")
        if s["view_role"]=="unknown":require(s["view_status"]=="unknown","unknown view status")
        else:require(s["view_status"]!="unknown" and "view_role" in kinds,"unsubstantiated view")
        if s["view_role"] in ("own","scout"):require(s["view_status"]=="verified_visible_context","own/scout needs directly reviewed view context")
        if s["publication_date"] is not None:require(date_ok(s["publication_date"]) and s["publication_status"] in ("verified_publication","source_claim") and "publication_date" in kinds,"publication date evidence")
        else:require(s["publication_status"] in ("listing_recency_only","unknown","not_applicable"),"null publication date status")
        cd=(s["capture_date_start"],s["capture_date_end"])
        if s["capture_status"] in ("verified_exact_date","bounded_estimate"):
            require(all(date_ok(x) for x in cd) and cd[0]<=cd[1] and "capture_date" in kinds,"capture date evidence")
            if s["capture_status"]=="verified_exact_date":require(cd[0]==cd[1],"exact date must be single day")
        else:require(cd==(None,None),"capture unknown cannot be publication proxy")
        if s["patch_status"]=="verified_exact_capture":require(s["patch_id"] is not None and "patch_context" in kinds,"exact patch evidence")
        else:require(s["patch_id"] is None,"source claims/context are not exact patch assignment")
        if s["patch_status"] in ("source_claim_only","context_compatible"):require("patch_context" in kinds,"patch context evidence missing")
        require((s["image_kind"]=="generated_fixture")== (cls=="synthetic"),"image partition")
    for e in release["evidence"]:
        s=idx["stills"][e["still_id"]];require(e["source_id"]==s["source_id"],"evidence not source-bound")
        b=e["bbox_xyxy_px"]
        if b is not None:
            require(bbox(b,s["width"],s["height"]) and e["bbox_norm"] is not None and all(abs(a-z)<1e-9 for a,z in zip(e["bbox_norm"],norm(b,s["width"],s["height"]))),"geometry mismatch")
        else:require(e["bbox_norm"] is None and e["roi_sha256"] is None,"hash/normalized box without source box")
        if e["roi_sha256"] is None:require(e["hash_basis"]=="not_available","missing hash basis")
        else:require(e["hash_basis"]!="not_available","missing digest interpretation")
        if e["kind"]=="visible_pixels":require(b is not None,"visible pixels require ROI")
    for m in release["metadata_links"]:
        e=idx["evidence"][m["evidence_id"]]
        if m["kind"] in ("capture_date","publication_date","patch_context","source_group"):require(e["kind"] in ("source_context","review_note"),"metadata type cannot be inferred from crop")
        if m["kind"]=="viewport":require(e["bbox_xyxy_px"]==idx["stills"][m["still_id"]]["viewport_xyxy_px"],"viewport evidence mismatch")
        if m["kind"]=="view_role" and idx["stills"][m["still_id"]]["view_status"]=="verified_visible_context":require(e["kind"]=="visible_pixels","verified view needs visible evidence")
    for sub in release["subjects"]:
        parent=sub["parent_subject_id"];seen={sub["id"]}
        while parent is not None:
            p=idx["subjects"][parent];require(parent not in seen and p["still_id"]==sub["still_id"],"subject parent cross-still/cycle");seen.add(parent);parent=p["parent_subject_id"]
    for c in release["catalogs"]:require(c["metadata_only"] and idx["sources"][c["source_id"]]["kind"]=="catalog","catalog metadata only")
    links={r["id"]:[] for r in release["claims"]};cands={r["id"]:[] for r in release["claims"]}
    for l in release["claim_evidence"]:
        c=idx["claims"][l["claim_id"]];e=idx["evidence"][l["evidence_id"]];require(e["still_id"]==c["still_id"],"cross-still claim evidence");links[c["id"]].append(e)
    for r in release["candidates"]:cands[r["claim_id"]].append(r)
    for c in release["claims"]:
        sub=idx["subjects"][c["subject_id"]];s=idx["stills"][c["still_id"]];field=c["field"];origin=c["origin"];status=c["status"];v=c["value"];ee=links[c["id"]];cc=cands[c["id"]]
        require(sub["still_id"]==c["still_id"] and ee,"source-local subject and evidence required")
        require(c["confidence"] is None,"no empirical probability qualification in still sidecar")
        require((status=="known")== (v is not None),"known value invariant")
        if origin=="machine_prediction":require(c["run_id"] is not None and c["reviewer_key"] is None and status!="known" and c["basis"]=="machine_only","machine output is candidate only")
        else:require(c["reviewer_key"] is not None and c["run_id"] is None,"manual/context reviewer separate")
        if origin=="source_context":require(status!="known" and c["basis"]=="source_context","context is not a visible label")
        if status=="known":
            require(origin in ("manual_label","adjudicated_label") and safe_value(field,v),"invalid known value")
            require(c["basis"] in ("visible_pixels","visible_text","reviewed_geometry","reviewed_icon") and any(e["kind"]=="visible_pixels" for e in ee),"known claim requires direct visible evidence")
            if field in GEOMETRY:
                require(bbox(v,s["width"],s["height"]) and any(e["bbox_xyxy_px"]==v for e in ee),"geometry label not same ROI")
            if field in IDENTITY:
                require(c["basis"]=="visible_text" or field=="item.identity" and c["basis"]=="reviewed_icon","identity needs direct name or reviewed item icon, not resemblance")
                ce=c["catalog_entry_id"];require(ce is not None and idx["catalog_entries"][ce]["canonical_key"]==v and idx["catalog_entries"][ce]["kind"]==("item" if field=="item.identity" else "unit"),"identity catalog mismatch")
            if field=="item.holder_relation":require(v in idx["subjects"] and idx["subjects"][v]["still_id"]==c["still_id"],"holder must be source-local subject; no inferred global identity")
        else:require(c["catalog_entry_id"] is None,"unknown claim cannot assign catalog identity")
        if field not in IDENTITY:require(c["catalog_entry_id"] is None,"nonidentity catalog assignment")
        if status in ("not_visible","not_applicable","redacted"):require(not cc,"hidden/nonapplicable claim must not contain candidates")
        if cc:require(status in ("ambiguous","unknown") and origin in ("machine_prediction","source_context","manual_label"),"candidate scope")
        require(sorted(r["rank"] for r in cc)==list(range(1,len(cc)+1)),"top-k ranks must be contiguous")
        for r in cc:
            require(r["probability"] is None and safe_value(field,r["value"]),"candidate raw score/value not probability")
            if field in GEOMETRY:require(bbox(r["value"],s["width"],s["height"]) and any(e["bbox_xyxy_px"]==r["value"] for e in ee),"candidate geometry must match source ROI")
            require((r["raw_score"] is None)==(r["score_kind"]=="rank_only"),"raw score contract")
            ce=r["catalog_entry_id"]
            if ce is not None:require(field in IDENTITY and idx["catalog_entries"][ce]["canonical_key"]==r["value"] and idx["catalog_entries"][ce]["kind"]==("item" if field=="item.identity" else "unit"),"candidate catalog mismatch")
    for rel in release["claim_relations"]:
        a,b=idx["claims"][rel["left_claim_id"]],idx["claims"][rel["right_claim_id"]]
        require(a["id"]!=b["id"] and (a["still_id"],a["subject_id"],a["field"])==(b["still_id"],b["subject_id"],b["field"]),"claim relation wrong source/subject/field")
    for c in release["claims"]:
        if c["origin"]=="adjudicated_label":
            require(any(r["left_claim_id"]==c["id"] and r["relation"]=="supersedes" and idx["claims"][r["right_claim_id"]]["origin"]=="manual_label" for r in release["claim_relations"]),"adjudication requires prior manual label, not model promotion")
    return idx
if __name__=="__main__":
    (HERE/"still-release.schema.json").write_text(json.dumps(schema(),indent=2)+"\n")
    (HERE/"still-schema.sql").write_text(ddl())
