"""Normalize locally authorized Match-V1 responses. Offline; no keys, network or raw export."""
import hashlib,json,math
from pathlib import Path
from contract import TABLES,VERSION
from checks import Invalid,parse,require,validate
def digest(b):return hashlib.sha256(b).hexdigest()
def short(x):return digest(x.encode())[:24]
def convert(paths,rights,note,synthetic=False):
    require(bool(paths),"need at least one JSON file");require(rights in {"permission","licensed","own"} and bool(note.strip()),"supply actual rights and scope")
    d={"schema_version":VERSION,"release_id":"match-"+short("".join(sorted(digest(Path(p).read_bytes()) for p in paths))),"description":"Terminal Match-V1 snapshots only; no video labels or decision-time features.",**{t:[] for t in TABLES}}
    def add(t,*values):
        assert len(values)==len(TABLES[t]);d[t].append(dict(zip(TABLES[t],values)))
    class_="synthetic" if synthetic else "real"; patches=set();seen=set()
    add("runs","match-v1-normalizer","TFT Atlas Match-V1 normalizer","1.0.0",digest(b"v1;local;sparse;terminal;no-player-identifiers"))
    for p in sorted(map(Path,paths)):
        doc=parse(p);meta=doc.get("metadata",{});inf=doc.get("info",{});ps=inf.get("participants")
        require(type(meta.get("match_id")) is str and bool(meta["match_id"]) and type(ps) is list and len(ps)>0,"missing match id or participants");require(type(meta.get("data_version")) in {str,int},"missing data_version")
        game="m-"+short(meta["match_id"]);require(game not in seen,"duplicate supplied match");seen.add(game)
        # Version 1 includes older variants where most participant fields were unreliable (Riot docs).
        conservative=str(meta["data_version"])=="1"
        rawhash=digest(p.read_bytes());src="s-"+rawhash[:24];group="g-"+game
        version=inf.get("game_version");require(type(version) is str and len(version)>0,"missing game_version")
        set_hint=inf.get("tft_set_core_name") or inf.get("tft_set_number") or "unknown"
        patchvals=(str(set_hint),version,str(inf.get("queue_id","unknown")),"und");patch="patch-"+short(json.dumps(patchvals))
        if patch not in patches:add("patches",patch,*patchvals);patches.add(patch)
        add("sources",src,"api","private-by-hash:"+rawhash,rawhash,rights,note,class_)
        add("split_groups",group,"unsplit","Requires independent cohort assignment and duplicate/creator/series review.")
        add("games",game,patch,"match-id-sha256:"+digest(meta["match_id"].encode()),group,class_,"No mapped game clock for terminal-only match summary; timed fields are null.")
        def fact(subject,key,value,pointer):
            f="f-"+short(subject+"|"+key);e="e-"+short(game+"|"+pointer)
            if e not in e_seen:
                add("evidence",e,game,src,None,None,None,None,pointer);e_seen.add(e)
            add("facts",f,game,None,subject,key,None,None,None,None,"api_reported","known" if value is not None else "unknown",value,None,"match-v1-normalizer","retrospective",None if value is not None else "Missing, null or unsupported in this version.")
            add("fact_evidence","fe-"+f,f,e)
        e_seen=set();game_entity="subject-"+game;add("entities",game_entity,game,"game",None,None)
        fact(game_entity,"match.api_data_version",str(meta["data_version"]),"/metadata/data_version")
        if type(inf.get("game_length")) in (int,float) and math.isfinite(inf["game_length"]) and inf["game_length"]>=0:fact(game_entity,"match.duration_seconds",inf["game_length"],"/info/game_length")
        for n,row in enumerate(ps):
            require(type(row) is dict,"bad participant")
            base="/info/participants/"+str(n);pid=game+"-p"+str(n);subject="subject-"+pid
            add("participants",pid,game,n,"player");add("entities",subject,game,"player",None,pid)
            fields={"placement":"outcome.placement","level":"player.final_level","last_round":"player.last_round_raw"}
            if not conservative:fields.update(gold_left="economy.final_gold",players_eliminated="combat.players_eliminated",total_damage_to_players="combat.total_damage_to_players",time_eliminated="outcome.time_eliminated_seconds")
            for k,field in fields.items():
                val=row.get(k);require(val is None or (type(val) in (int,float) and math.isfinite(val)),f"unexpected {k} shape")
                fact(subject,field,val,base+("/"+k if k in row else ""))
            if conservative:continue
            for k in ("augments","traits","units"):
                vals=row.get(k)
                require(vals is None or type(vals) is list,"bad "+k)
                fact(subject,"terminal."+k+"_count",len(vals) if vals is not None else None,base+("/"+k if k in row else ""))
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
                up=base+f"/units/{i}";fact(x,"unit.final_reported_key",key,up+("/character_id" if "character_id" in u else ""))
                if type(u.get("tier")) is int:fact(x,"unit.final_star_level",u["tier"],up+"/tier")
                # Preserve both ID representations without assuming array indices form a crosswalk.
                for k in ("itemNames","items"):
                    arr=u.get(k)
                    require(arr is None or (type(arr) is list and all(type(v) is (str if k=="itemNames" else int) for v in arr)),"unknown "+k+" shape")
                    fact(x,"unit.reported_"+k,arr,up+("/"+k if k in u else ""))
                arr=u.get("itemNames");k="itemNames"
                if arr is None:arr=u.get("items");k="items"
                for j,item in enumerate(arr or []):
                    it=x+"-item"+str(j);add("entities",it,game,"item",str(item) if k=="itemNames" else "legacy-numeric:"+str(item),pid)
                    fact(it,"item.final_holder",x,up+f"/{k}/{j}")
    validate(d);return d

