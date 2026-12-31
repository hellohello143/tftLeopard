"""Fixed offline metadata-only agent workflow demo using published synthetic contracts."""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
T="tft-intelligence/"
S="tft-vision-next/text-stockpile/"
DISC=T+"tool-discovery-v2/discover_v2.py"
PRE=S+"agent-preflight/preflight.py"
ALIGN=S+"static-alignment-preflight/align.py"
AVAIL=T+"workstreams/schema/field-availability/availability.py"
BUILD=T+"workstreams/schema/tftdb.py"
RELEASE=T+"workstreams/schema/example/release.json"
REQ=T+"annotation-requirements/planner.py"
DEMO_SOURCES={
    T+"AGENT_GUIDE.md",DISC,T+"tool-discovery-v2/extension.json",T+"tool-discovery/registry.json",T+"tool-discovery/discover.py",
    PRE,S+"query_v2.py",S+"test_query_v2.py",ALIGN,AVAIL,BUILD,T+"workstreams/schema/contract.py",T+"workstreams/schema/checks.py",
    T+"workstreams/schema/schema.sql",RELEASE,REQ,T+"annotation-requirements/packs.json",T+"workstreams/ontology/fields.json",
}
OPTIONAL_GUIDE_SOURCES={S+"current-catalog-readiness/readiness.py",S+"current-catalog-readiness/OFFICIAL-OBSERVATIONS.json"}
ALLOWED_CLIS={DISC,PRE,ALIGN,AVAIL,BUILD,REQ}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def check_pins(root):
    with (HERE/"DEPENDENCY-PINS.json").open("rb") as f:raw=f.read(131073)
    require(len(raw)<=131072,"dependency manifest bounds")
    d=json.loads(raw)
    require(d["schema_version"]==1 and d["baseline_commit"]=="19d2812150be7e6cee65c30135434a992a81ccbe","dependency pin manifest identity")
    require(set(d["pins"])==DEMO_SOURCES|OPTIONAL_GUIDE_SOURCES,"dependency pin scope")
    for name in sorted(DEMO_SOURCES):
        p=Path(root)/name;pin=d["pins"][name]
        require(pin["status"]=="published_baseline" and type(pin["bytes"]) is int and 0<pin["bytes"]<=2_000_000,"demo dependency not confirmed published at baseline")
        require(not any((Path(root)/Path(*name.split("/")[:i])).is_symlink() for i in range(1,len(name.split("/"))+1)),"symlinked demo dependency")
        with p.open("rb") as f:b=f.read(pin["bytes"]+1)
        git=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
        require(len(b)==pin["bytes"] and hashlib.sha256(b).hexdigest()==pin["sha256"] and git==pin["git_blob_sha1"],
                "demo dependency pin mismatch")
    return len(DEMO_SOURCES)

def call(root,script,args=(),request=None):
    require(script in ALLOWED_CLIS,"unrecognized demo CLI")
    cmd=[sys.executable,str(Path(root)/script),*map(str,args)]
    out=subprocess.run(cmd,input=json.dumps(request) if request is not None else None,
                       text=True,capture_output=True,timeout=20,check=True,shell=False,cwd=root)
    require(len(out.stdout)<=1_000_000,"unexpected demo output bound")
    return json.loads(out.stdout)

def make_terminal_metadata(tmp,root):
    # Existing generated test DDL; populate only corpus metadata, no terminal rows at all.
    sys.path.insert(0,str(Path(root)/S))
    from test_query_v2 import DDL
    for c in ("ranked2020","ranked2022","set4_2021","set65_2022"):
        with contextlib.closing(sqlite3.connect(tmp/("export-"+c+".sqlite"))) as db:
            db.executescript(DDL)
            db.execute("INSERT INTO corpora VALUES(?,?,?,?,?)",(c,2,"a"*64,"b"*64,"generated-fixture"))
            db.execute("INSERT INTO completed_corpora VALUES(?)",(c,));db.commit()
    static=tmp/"fixture-static.sqlite"
    with contextlib.closing(sqlite3.connect(static)) as db:
        db.executescript("""CREATE TABLE version_catalog(version TEXT PRIMARY KEY,list_sha256 TEXT);
         CREATE TABLE sources(version TEXT,kind TEXT,url TEXT PRIMARY KEY,sha256 TEXT,bytes INT,provider_version TEXT,status TEXT,n_rows INT);
         CREATE TABLE entities(version TEXT,kind TEXT,id TEXT,payload TEXT);""")
        db.execute("INSERT INTO version_catalog VALUES(?,?)",("12.23.1","c"*64))
        db.execute("INSERT INTO sources VALUES(?,?,?,?,?,?,?,?)",("12.23.1","champion",
             "https://ddragon.leagueoflegends.com/cdn/12.23.1/data/en_US/tft-champion.json","d"*64,123,"12.23.1","ok",5))
        db.commit()
    return static

def route_demo():
    checked=check_pins(ROOT)
    with tempfile.TemporaryDirectory(prefix="tft-generated-metadata-demo-") as work:
        tmp=Path(work)
        static=make_terminal_metadata(tmp,ROOT)
        disc=call(ROOT,DISC,("--root",ROOT,"--task","query_terminal","--verify"))
        discovered={t["id"]:t for t in disc["tools"]}
        require({"terminal-preflight","terminal-stockpile"}<=discovered.keys(),"terminal discovery incomplete")
        require(all(v=="match" for k in ("terminal-preflight","terminal-stockpile")
                    for v in discovered[k]["indexed_source_pin_status"].values()),"terminal discovery pin mismatch")
        # Discovery is read-only; do not execute any returned argv templates.
        q={"grain":"terminal_variant","purpose":"retrospective_local_coverage","fields":["units_raw"],
           "patch":{"mode":"source_reported","value":"10.25"},"region":{"mode":"publisher_scope","value":"EUW"}}
        terminal=call(ROOT,PRE,("--root",tmp),q)
        candidate=[x["corpus"] for x in terminal["candidates"] if x["status"]=="queryable_if_authorized"]
        require(candidate==["set4_2021"] and terminal["terminal_payloads_read"]==0,"wrong terminal routing")
        refused=call(ROOT,PRE,("--root",tmp),q|{"purpose":"decision_time","grain":"frame"})
        require(all(t["status"]=="unsupported" for t in refused["candidates"]),"terminal decision route must reject")
        align=call(ROOT,ALIGN,("--root",tmp,"--static-db",static),{
            "corpus":"ranked2022","publisher_revision":2,"source_version":{"kind":"filename_build","value":"12.23"},
            "set_id":"8","queue":"fixture","locale":"en_US","catalog_version":"12.23.1","catalog_kind":"champion",
            "source_namespace":"ranked2022_unit_dictionary_key","namespace_prefix":"TFT8_","bridge":None})
        require(align["status"]=="blocked" and align["reasons"]==["independent_build_and_namespace_bridge_required"],"missing bridge must reject")
        # Build only the known synthetic release, never any external/real inputs.
        atlas=tmp/"synthetic-atlas.sqlite"
        call(ROOT,BUILD,("build",ROOT/RELEASE,atlas))
        with contextlib.closing(sqlite3.connect(atlas.as_uri()+"?mode=ro",uri=True)) as db:
            release_sha=db.execute("SELECT value FROM release_meta WHERE key='payload_sha256'").fetchone()[0]
            cfg=db.execute("SELECT config_sha256 FROM runs WHERE id='run-v1'").fetchone()[0]
        field=call(ROOT,AVAIL,(atlas,),{"release_payload_sha256":release_sha,"patch_id":"demo","set_id":"synthetic-set",
            "game_version":"fixture.1","queue":"fixture","locale":"en_US","run_id":"run-v1","run_config_sha256":cfg,
            "dataset_class":"synthetic","split":"unsplit","fields":["economy.gold","shop.slot.champion","shop.offer_entity_id","board.occupancy"]})
        by={x["field"]:x for x in field["fields"]}
        require(by["economy.gold"]["disposition_counts"]["known_observed"]==2,"synthetic observed fixture mismatch")
        require(by["shop.slot.champion"]["disposition_counts"]["not_visible"]==1,"synthetic hidden fixture mismatch")
        require(by["shop.offer_entity_id"]["availability"]==by["board.occupancy"]["availability"]=="no_assertion_recorded","absence expected")
        # Field availability aggregates are not independent annotation receipts; do not translate
        # shop.slot.champion (synthetic Atlas name) into ontology shop.offer_entity_id.
        requirements=call(ROOT,REQ,request={"scope":{"set_id":"synthetic-set","game_version":"fixture.1","queue":"fixture",
            "locale":"en_US","hud_layout":"fixture640","dataset_class":"synthetic"},
            "purpose":"offline_annotation_planning","packs":[],"fields":["economy.gold","board.occupancy","shop.offer_entity_id","unit.track_id"],
            "receipts":[]})
        require(all(r["readiness"]=="no_source_metadata_declared" for r in requirements["fields"]),"metadata counts must not promote review readiness")
        return {"dataset_class":"synthetic","published_baseline_dependency_pins_checked":checked,
                "terminal_discovery_verified":True,"terminal_coverage_candidate_count":len(candidate),
                "terminal_decision_candidates":0,"static_alignment_status":align["status"],
                "field_availability":{"observed_gold_assertions":2,"hidden_shop_fixture_assertions":1,
                                      "requested_fields_without_assertions":2},
                "annotation_fields_requiring_receipt_or_collection":len(requirements["fields"]),
                "terminal_payloads_read":0,"entity_rows_read":0,"actual_evidence_validated":False,
                "actual_rights_verified":False,"temporal_or_model_qualified":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.parse_args()
    try:print(json.dumps(route_demo(),indent=2))
    except (ValueError,OSError,subprocess.SubprocessError,KeyError,TypeError):p.exit(2,"generated demo unavailable or validation failed\n")
