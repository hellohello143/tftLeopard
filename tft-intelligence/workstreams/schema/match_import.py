"""Normalize locally authorized Match-V1 responses. Offline; no keys, network or raw export."""
import hashlib,json,math,re,argparse,datetime,os
from pathlib import Path
from contract import TABLES,VERSION
from checks import Invalid,parse,require,validate
def digest(b):return hashlib.sha256(b).hexdigest()
MAX_PAYLOAD_BYTES=64*1024*1024
MAX_RECEIPT_BYTES=64*1024
def read_exact_json(path,max_bytes):
    with Path(path).open("rb") as f:raw=f.read(max_bytes+1)
    require(len(raw)<=max_bytes,"local JSON exceeds size bound")
    def pairs(rows):
        out={}
        for k,v in rows:require(k not in out,"duplicate JSON key "+k);out[k]=v
        return out
    def constant(v):raise Invalid("nonfinite "+v)
    try:doc=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=constant)
    except (UnicodeError,json.JSONDecodeError) as e:raise Invalid("invalid local JSON") from e
    return digest(raw),doc
def short(x):return digest(x.encode())[:24]
RECEIPT_VERSION="tftleopard-match-v1-source-receipt/1.0"
PROVIDER="riot_tft_match_v1"
REGIONS={"americas","asia","europe","sea"}
RIGHTS={"permission","licensed","own"}
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def valid_sha(s):return type(s) is str and re.fullmatch(r"[0-9a-f]{64}",s) is not None
def positive_version(v):
    require(type(v) in (int,str) and re.fullmatch(r"[1-9][0-9]{0,5}",str(v)) is not None,"invalid or unknown data_version; expected positive canonical integer token")
    return str(v)
def utc_receipt_time(x):
    if x is None:return None
    require(type(x)is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z",x) is not None,"receipt retrieval time must be explicit UTC ISO timestamp or null")
    try:datetime.datetime.fromisoformat(x[:-1]+"+00:00")
    except ValueError:raise Invalid("invalid receipt retrieval time")
    return x
def make_receipt(payload_sha256,routing_region,rights,retrieved_at_utc=None):
    require(valid_sha(payload_sha256),"receipt payload hash required");require(type(routing_region)is str and routing_region in REGIONS,"unsupported explicit regional routing group");require(type(rights)is str and rights in RIGHTS,"receipt requires actual terminal-analysis rights")
    body={"schema_version":RECEIPT_VERSION,"payload_sha256":payload_sha256,"provider":PROVIDER,"routing_region":routing_region,"source_scope":"terminal_match_summary_only","rights":rights,"retrieved_at_utc":utc_receipt_time(retrieved_at_utc),"training_permission_inferred":False,"redistribution_permission_inferred":False,"provider_authentication_verified":False}
    return body|{"receipt_seal_sha256":digest(canonical(body).encode())}
def verify_receipt(doc,payload_sha256,rights):
    expected=make_receipt(payload_sha256,doc.get("routing_region") if type(doc)is dict else None,rights,doc.get("retrieved_at_utc") if type(doc)is dict else None)
    require(type(doc)is dict and doc==expected and all(type(doc[k])is bool for k in ("training_permission_inferred","redistribution_permission_inferred","provider_authentication_verified")),"receipt scope/provider/region/rights/payload/seal mismatch or unexpected fields")
    return expected
def field_presence(row,key):
    if key not in row:return "missing"
    return "explicit_null" if row[key] is None else "present"
def optional_metadata(inf):
    out={}
    for k in ("tft_set_core_name","tft_set_number","queue_id","game_datetime"):
        v=inf.get(k);presence=field_presence(inf,k)
        if v is not None:
            if k=="tft_set_core_name":require(type(v)is str and v.strip()==v and bool(v) and v.casefold()!="unknown" and len(v)<=128 and not any(ord(c)<32 for c in v),"invalid set core name")
            elif k=="tft_set_number":require(type(v)in (int,str) and re.fullmatch(r"[1-9][0-9]{0,5}",str(v)) is not None,"invalid set number")
            elif k=="queue_id":require(type(v)in (int,str) and re.fullmatch(r"(?:0|[1-9][0-9]{0,8})",str(v)) is not None,"invalid queue ID")
            else:require(type(v)is int and 946684800000<=v<4102444800000,"invalid game_datetime Unix milliseconds (2000–2100 range)")
        out[k]={"value":v,"presence":presence}
    return out

def convert(paths,rights,note,synthetic=False,receipts=None,terminal_metadata=False,require_receipts=False):
    require(bool(paths),"need at least one JSON file");require(rights in RIGHTS and type(note)is str and bool(note.strip()),"supply actual rights and scope")
    require(type(terminal_metadata)is bool and type(require_receipts)is bool,"invalid import flags")
    source_docs=[read_exact_json(p,MAX_PAYLOAD_BYTES)for p in sorted(map(Path,paths))];rawhashes={h for h,_ in source_docs};receipt_map={}
    for rp in receipts or []:
        rh,doc=read_exact_json(rp,MAX_RECEIPT_BYTES);h=doc.get("payload_sha256") if type(doc)is dict else None
        require(valid_sha(h) and h in rawhashes and h not in receipt_map,"orphan/duplicate receipt payload")
        sealed=verify_receipt(doc,h,rights);receipt_map[h]=(sealed,rh)
    require(not require_receipts or set(receipt_map)==rawhashes,"receipt required for every input payload")
    profile={"rawhashes":sorted(rawhashes),"receipt_hashes":sorted(x[1]for x in receipt_map.values()),"terminal_metadata":terminal_metadata,"require_receipts":require_receipts,"synthetic":synthetic,"rights":rights,"rights_note_sha256":digest(note.encode())}
    d={"schema_version":VERSION,"release_id":"match-"+short(canonical(profile)),"description":"Terminal Match-V1 snapshots only; no video labels or decision-time features.",**{t:[] for t in TABLES}}
    def add(t,*values):
        assert len(values)==len(TABLES[t]);d[t].append(dict(zip(TABLES[t],values)))
    class_="synthetic" if synthetic else "real"; patches=set();seen=set()
    add("runs","match-v1-normalizer","TFT Atlas Match-V1 normalizer","1.1.0",digest(canonical({"policy":"local;sparse;terminal;no-player-identifiers;version-separated-patches;source-receipt","terminal_metadata":terminal_metadata}).encode()))
    for rawhash,doc in source_docs:
        require(type(doc)is dict and type(doc.get("metadata"))is dict and type(doc.get("info"))is dict,"invalid Match-V1 metadata/info");meta=doc["metadata"];inf=doc["info"];ps=inf.get("participants")
        require(type(meta.get("match_id")) is str and bool(meta["match_id"].strip()) and type(ps) is list and len(ps)>0,"missing match id or participants");dv=positive_version(meta.get("data_version"))
        game="m-"+short(meta["match_id"]);require(game not in seen,"duplicate supplied match");seen.add(game)
        # Version 1 includes older variants where most participant fields were unreliable (Riot docs).
        conservative=dv=="1";supported=dv in ("1","2");rich=dv=="2"
        version_support="documented_v1_conservative"if conservative else "tested_v2_terminal"if rich else "unknown_numeric_schema_quarantined"
        src="s-"+rawhash[:24];group="g-"+game
        raw_version=inf.get("game_version");valid_text=type(raw_version)is str and raw_version.strip()==raw_version and bool(raw_version) and len(raw_version)<=512 and not any(ord(c)<32 for c in raw_version)
        # A plausible dotted numeric version is only a source report, not a
        # verified build. Any unrecognized/placeholder token must not join patches.
        plausible=bool(valid_text and (re.search(r"[0-9]+\.[0-9]+",raw_version) or synthetic and re.fullmatch(r"fixture\.[0-9]+",raw_version)))
        version_validity="reported_format_unverified" if plausible else "unknown_or_placeholder"
        version=raw_version if plausible else "unknown";raw_version_value=raw_version if valid_text else None
        md=optional_metadata(inf);core=md["tft_set_core_name"]["value"];sn=md["tft_set_number"]["value"];qid=md["queue_id"]["value"]
        set_hint=core if core is not None else sn if sn is not None else "unknown"
        patchvals=(str(set_hint),version,str(qid) if qid is not None else "unknown","und")
        # Exact API version/facets, not inferred aliases: insufficient facets isolate this match.
        identity={"data_version":dv,"game_version":version,"set_core":md["tft_set_core_name"],"set_number":md["tft_set_number"],"queue":md["queue_id"]}
        if rawhash in receipt_map:
            identity["receipt_provider"]=receipt_map[rawhash][0]["provider"];identity["receipt_region"]=receipt_map[rawhash][0]["routing_region"]
        if not plausible or not supported or (core is None and sn is None) or qid is None:identity["incomplete_metadata_match_scope"]=game
        patch="patch-"+short(canonical(identity))
        if patch not in patches:add("patches",patch,*patchvals);patches.add(patch)
        add("sources",src,"api","private-by-hash:"+rawhash,rawhash,rights,note,class_)
        add("split_groups",group,"unsplit","Requires independent cohort assignment and duplicate/creator/series review.")
        add("games",game,patch,"match-id-sha256:"+digest(meta["match_id"].encode()),group,class_,"No mapped game clock for terminal-only match summary; timed fields are null.")
        def fact(subject,key,value,pointer,*,presence=None,source_id=src,mode="api_reported",extra_note=None):
            f="f-"+short(subject+"|"+key);e="e-"+short(game+"|"+source_id+"|"+pointer)
            if e not in e_seen:
                add("evidence",e,game,source_id,None,None,None,None,pointer);e_seen.add(e)
            reason=("presence="+presence) if presence else None
            if extra_note:reason=(reason+"; " if reason else "")+extra_note
            if reason is None and value is None:reason="Missing, null or unsupported in this version."
            add("facts",f,game,None,subject,key,None,None,None,None,mode,"known" if value is not None else "unknown",value,None,"match-v1-normalizer","retrospective",reason)
            add("fact_evidence","fe-"+f,f,e)
        e_seen=set();game_entity="subject-"+game;add("entities",game_entity,game,"game",None,None)
        fact(game_entity,"match.api_data_version",dv,"/metadata/data_version",extra_note="Raw positive reported token; provider schema support not inferred.")
        fact(game_entity,"match.api_data_version_support",version_support,"/metadata/data_version",mode="annotated",extra_note="Local schema interpretation policy, not an API authentication claim.")
        fact(game_entity,"match.game_version_validity",version_validity,"/info/game_version"if "game_version"in inf else "/info",mode="annotated",extra_note="Local format assessment only; not verified capture build.")
        if terminal_metadata:
            for k,field in (("tft_set_core_name","match.set_core_name_raw"),("tft_set_number","match.set_number_raw"),("queue_id","match.queue_id_raw"),("game_datetime","match.game_datetime_unix_ms")):
                m=md[k];extra="API-reported wall-clock epoch milliseconds; not game/frame time." if k=="game_datetime" else "Raw source facet; no cross-set/version/queue alias inferred."
                fact(game_entity,field,m["value"],"/info/"+k if m["presence"]!="missing" else "/info",presence=m["presence"],extra_note=extra)
            fact(game_entity,"match.game_version_raw",raw_version_value,"/info/game_version"if "game_version"in inf else "/info",presence=field_presence(inf,"game_version"),extra_note="Raw source string, version validity separate; unrecognized/placeholder token isolated from shared patch grouping.")
        if rawhash in receipt_map:
            rec,rh=receipt_map[rawhash];rs="receipt-"+rh[:24];add("sources",rs,"manual","private-receipt-by-hash:"+rh,rh,"metadata_only","Caller-attested terminal receipt. Seal and payload binding checked, no provider authentication or new rights grant.",class_)
            for key,field in (("provider","match.receipt_provider"),("routing_region","match.receipt_routing_region"),("source_scope","match.receipt_scope"),("retrieved_at_utc","match.receipt_retrieved_at_utc"),("receipt_seal_sha256","match.receipt_seal_sha256"),("payload_sha256","match.receipt_payload_sha256"),("provider_authentication_verified","match.receipt_provider_authentication_verified")):
                val=rec[key];fact(game_entity,field,val,"/"+key,presence="explicit_null" if val is None else "present",source_id=rs,mode="annotated",extra_note="Caller-attested receipt; local hash binding only, retrospective, not API authentication or game/frame time.")
        duration=inf.get("game_length");duration_ok=type(duration)in (int,float)and math.isfinite(duration)and duration>=0
        if terminal_metadata:
            require(duration is None or duration_ok,"invalid game_length seconds");fact(game_entity,"match.duration_seconds",duration,"/info/game_length" if "game_length"in inf else "/info",presence=field_presence(inf,"game_length"),extra_note="Terminal duration report; no frame or game-clock mapping.")
        elif duration_ok:fact(game_entity,"match.duration_seconds",duration,"/info/game_length",presence="present")
        for n,row in enumerate(ps):
            require(type(row) is dict,"bad participant")
            base="/info/participants/"+str(n);pid=game+"-p"+str(n);subject="subject-"+pid
            add("participants",pid,game,n,"player");add("entities",subject,game,"player",None,pid)
            fields={"placement":"outcome.placement","level":"player.final_level","last_round":"player.last_round_raw"}
            if rich:fields.update(gold_left="economy.final_gold",players_eliminated="combat.players_eliminated",total_damage_to_players="combat.total_damage_to_players",time_eliminated="outcome.time_eliminated_seconds")
            for k,field in fields.items():
                val=row.get(k)if supported else None;require(val is None or (type(val) in (int,float) and math.isfinite(val)),f"unexpected {k} shape")
                fact(subject,field,val,base+("/"+k if k in row else ""),presence=field_presence(row,k),extra_note=None if supported else "Schema support unknown; source participant value not interpreted.")
            if not rich:continue
            for k in ("augments","traits","units"):
                vals=row.get(k)
                require(vals is None or type(vals) is list,"bad "+k)
                fact(subject,"terminal."+k+"_count",len(vals) if vals is not None else None,base+("/"+k if k in row else ""),presence=field_presence(row,k))
            for i,a in enumerate(row.get("augments") or []):
                require(type(a) is str,"unknown augment shape");x=pid+"-aug"+str(i)
                add("entities",x,game,"augment",a,pid);fact(x,"augment.final_reported_key",a,base+f"/augments/{i}")
            for i,t in enumerate(row.get("traits") or []):
                require(type(t) is dict and type(t.get("name")) is str,"unknown trait shape");x=pid+"-trait"+str(i)
                add("entities",x,game,"trait",t["name"],pid);fact(x,"trait.final_reported_key",t["name"],base+f"/traits/{i}/name")
                for k in ("tier_current","tier_total","num_units","style"):
                    if k in t and type(t[k]) is int:fact(x,"trait."+k,t[k],base+f"/traits/{i}/{k}")
            for i,u in enumerate(row.get("units") or []):
                require(type(u) is dict,"bad unit")
                key=u.get("character_id");require(key is None or type(key) is str,"bad character_id")
                x=pid+"-unit"+str(i);add("entities",x,game,"unit",key,pid)
                up=base+f"/units/{i}";fact(x,"unit.final_reported_key",key,up+("/character_id" if "character_id" in u else ""),presence=field_presence(u,"character_id"))
                if type(u.get("tier")) is int:fact(x,"unit.final_star_level",u["tier"],up+"/tier")
                # Preserve both ID representations without assuming array indices form a crosswalk.
                for k in ("itemNames","items"):
                    arr=u.get(k)
                    require(arr is None or (type(arr) is list and all(type(v) is (str if k=="itemNames" else int) for v in arr)),"unknown "+k+" shape")
                    fact(x,"unit.reported_"+k,arr,up+("/"+k if k in u else ""),presence=field_presence(u,k))
                arr=u.get("itemNames");k="itemNames"
                if arr is None:arr=u.get("items");k="items"
                for j,item in enumerate(arr or []):
                    it=x+"-item"+str(j);add("entities",it,game,"item",str(item) if k=="itemNames" else "legacy-numeric:"+str(item),pid)
                    fact(it,"item.final_holder",x,up+f"/{k}/{j}")
    validate(d);return d


if __name__=="__main__":
    a=argparse.ArgumentParser(description="Create a caller-attested receipt for an authorized local Match-V1 payload; no network.")
    a.add_argument("--input",required=True,type=Path);a.add_argument("--region",required=True,choices=sorted(REGIONS));a.add_argument("--rights",required=True,choices=sorted(RIGHTS));a.add_argument("--retrieved-at-utc");a.add_argument("--out",required=True,type=Path);x=a.parse_args()
    rawhash,_=read_exact_json(x.input,MAX_PAYLOAD_BYTES);r=make_receipt(rawhash,x.region,x.rights,x.retrieved_at_utc)
    fd=os.open(x.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf8") as f:f.write(canonical(r)+"\n")
    print(json.dumps({"receipt_seal_sha256":r["receipt_seal_sha256"],"provider_authentication_verified":False}))
