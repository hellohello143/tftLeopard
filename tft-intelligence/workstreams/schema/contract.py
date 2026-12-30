"""TFT Atlas normalized release contract (JSON Schema 2020-12 / SQLite)."""
import json
from pathlib import Path

VERSION="1.0.0"
STAGE=["train","validation","test","unsplit"]
METHOD=["observed","inferred","api_reported","annotated","derived"]
STATUS=["known","unknown","not_visible","not_applicable","redacted","ambiguous"]
def enum(*a):return {"type":"string","enum":list(a)}
def num(lo=None,hi=None,integer=False):
    d={"type":"integer" if integer else "number"}
    if lo is not None:d["minimum"]=lo
    if hi is not None:d["maximum"]=hi
    return d
def maybe(s):return {"anyOf":[s,{"type":"null"}]}
ID={"type":"string","pattern":r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$"}
TEXT={"type":"string","minLength":1}
HASH={"type":"string","pattern":"^[0-9a-f]{64}$"}
MS=num(0,integer=True)
PROB=num(0,1)
BBOX={"type":"array","minItems":4,"maxItems":4,"items":PROB}
VALUE={} # non-null JSON iff status=known, checked in model and validator.
BOOL={"type":"boolean"}
SYN=enum("synthetic","real")
# All columns required. Unknowns use explicit JSON null, never magical defaults.
TABLES={
 "patches":dict(id=ID,set_id=TEXT,game_version=TEXT,queue=TEXT,locale=TEXT),
 "sources":dict(id=ID,kind=enum("vod","image","api","manual","catalog","fixture"),locator=TEXT,sha256=HASH,rights=enum("own","permission","licensed","metadata_only","unknown"),rights_note=TEXT,dataset_class=SYN),
 "runs":dict(id=ID,tool=TEXT,version=TEXT,config_sha256=HASH),
 "split_groups":dict(id=ID,partition=enum(*STAGE),reason=TEXT),
 "games":dict(id=ID,patch_id=ID,canonical_key=TEXT,group_id=ID,dataset_class=SYN,clock_definition=TEXT),
 "participants":dict(id=ID,game_id=ID,seat=num(0,integer=True),role=enum("player","observer")),
 "rounds":dict(id=ID,game_id=ID,stage=num(1,integer=True),round=num(1,integer=True),start_ms=MS,end_ms=MS),
 "entities":dict(id=ID,game_id=ID,kind=enum("player","unit","item","shop_slot","hex","augment","trait","encounter","round","game","other"),catalog_key=maybe(TEXT),owner_id=maybe(ID)),
 "segments":dict(id=ID,game_id=ID,source_id=ID,pov_id=maybe(ID),src_start_ms=MS,src_end_ms=MS,game_start_ms=MS,game_end_ms=MS,alignment=enum("confirmed","estimated","unmapped"),view=enum("player","broadcast","postgame","unknown")),
 "evidence":dict(id=ID,game_id=ID,source_id=ID,segment_id=maybe(ID),src_start_ms=maybe(MS),src_end_ms=maybe(MS),bbox=maybe(BBOX),pointer=TEXT),
 "facts":dict(id=ID,game_id=ID,round_id=maybe(ID),subject_id=ID,field=TEXT,pov_id=maybe(ID),start_ms=maybe(MS),end_ms=maybe(MS),available_ms=maybe(MS),mode=enum(*METHOD),status=enum(*STATUS),value=VALUE,confidence=maybe(PROB),run_id=ID,access=enum("pov","retrospective"),note=maybe(TEXT)),
 "events":dict(id=ID,game_id=ID,round_id=maybe(ID),pov_id=maybe(ID),kind=TEXT,actor_id=maybe(ID),target_id=maybe(ID),item_id=maybe(ID),earliest_ms=maybe(MS),latest_ms=maybe(MS),available_ms=maybe(MS),mode=enum(*METHOD),confidence=maybe(PROB),run_id=ID,access=enum("pov","retrospective")),
 "fact_evidence":dict(id=ID,fact_id=ID,evidence_id=ID),
 "event_evidence":dict(id=ID,event_id=ID,evidence_id=ID),
 "lineage":dict(id=ID,parent_fact_id=ID,child_fact_id=ID,operation=TEXT),
 "event_inputs":dict(id=ID,event_id=ID,fact_id=ID),
 "relations":dict(id=ID,left_fact_id=ID,right_fact_id=ID,relation=enum("conflicts","corroborates","supersedes"),reason=TEXT),
 "equivalences":dict(id=ID,left_game_id=ID,right_game_id=ID,reason=enum("same_game","replay_or_mirror","shared_series","shared_creator","human_group"),note=TEXT)
}
REF={
 "games":{"patch_id":"patches","group_id":"split_groups"},"participants":{"game_id":"games"},"rounds":{"game_id":"games"},
 "entities":{"game_id":"games","owner_id":"participants"},"segments":{"game_id":"games","source_id":"sources","pov_id":"participants"},
 "evidence":{"game_id":"games","source_id":"sources","segment_id":"segments"},
 "facts":{"game_id":"games","round_id":"rounds","subject_id":"entities","pov_id":"participants","run_id":"runs"},
 "events":{"game_id":"games","round_id":"rounds","actor_id":"entities","target_id":"entities","item_id":"entities","pov_id":"participants","run_id":"runs"},
 "fact_evidence":{"fact_id":"facts","evidence_id":"evidence"},"event_evidence":{"event_id":"events","evidence_id":"evidence"},
 "lineage":{"parent_fact_id":"facts","child_fact_id":"facts"},"event_inputs":{"event_id":"events","fact_id":"facts"},
 "relations":{"left_fact_id":"facts","right_fact_id":"facts"},"equivalences":{"left_game_id":"games","right_game_id":"games"}}
def obj(fields):return {"type":"object","properties":fields,"required":list(fields),"additionalProperties":False}
def schema():
    root=obj({"schema_version":{"const":VERSION},"release_id":ID,"description":TEXT,
     **{k:{"type":"array","items":{"$ref":"#/$defs/"+k}} for k in TABLES}})
    defs={k:obj(v) for k,v in TABLES.items()}
    defs["facts"]["allOf"]=[{"if":{"properties":{"status":{"const":"known"}}},"then":{"properties":{"value":{"not":{"type":"null"}}}},"else":{"properties":{"value":{"type":"null"}}}}]
    return {"$schema":"https://json-schema.org/draft/2020-12/schema","title":"TFT evidence store release",**root,"$defs":defs}
def ddl():
    lines=["PRAGMA foreign_keys=ON;", "CREATE TABLE release_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);"]
    for t,fields in TABLES.items():
        cols=[]
        for k,s in fields.items():
            v=s.get("anyOf",[s])[0];typ=v.get("type")
            sqltype={"integer":"INTEGER","number":"REAL","boolean":"INTEGER"}.get(typ,"TEXT")
            col=f'"{k}" {sqltype}'
            if k=="id":col+=" PRIMARY KEY NOT NULL"
            elif "anyOf" not in s and k!="value":col+=" NOT NULL"
            if "enum" in v:col+=' CHECK ("'+k+'" IN ('+','.join("'"+x+"'" for x in v["enum"])+'))'
            if k in REF.get(t,{}):col+=f' REFERENCES "{REF[t][k]}"(id)'
            cols.append(col)
        if t=="facts":cols+=["CHECK(end_ms>start_ms)","CHECK((status='known')=(value IS NOT NULL))"]
        if t=="events":cols+=["CHECK(latest_ms>=earliest_ms)"]
        if t=="participants":cols+=["UNIQUE(game_id,seat)"]
        if t=="rounds":cols+=["UNIQUE(game_id,stage,round)","CHECK(end_ms>start_ms)"]
        if t=="fact_evidence":cols+=["UNIQUE(fact_id,evidence_id)"]
        if t=="event_evidence":cols+=["UNIQUE(event_id,evidence_id)"]
        lines+=['CREATE TABLE "'+t+'" ('+", ".join(cols)+');']
    for name,t,cols in [
        ("state_at","facts","game_id,pov_id,access,start_ms,end_ms,available_ms"),("entity_state","facts","subject_id,field,start_ms"),
        ("event_at","events","game_id,pov_id,access,available_ms,earliest_ms"),("replay_evidence","evidence","source_id,src_start_ms"),
        ("fact_by_evidence","fact_evidence","evidence_id"),("event_by_evidence","event_evidence","evidence_id"),
        ("split_query","games","group_id"),("lineage_query","lineage","child_fact_id"),
        ("source_hash","sources","sha256"),("source_by_game","segments","game_id,source_id")]:
        lines.append(f"CREATE INDEX {name} ON {t} ({cols});")
    for t in ["release_meta",*TABLES]:
        for op in ["UPDATE","DELETE"]:
            lines.append(f"CREATE TRIGGER freeze_{t}_{op} BEFORE {op} ON {t} BEGIN SELECT RAISE(ABORT,'immutable release: create new version'); END;")
    return "\n".join(lines)+"\n"
if __name__=="__main__":
    p=Path(__file__).resolve().parent
    (p/"release.schema.json").write_text(json.dumps(schema(),indent=2)+"\n")
    (p/"schema.sql").write_text(ddl())

