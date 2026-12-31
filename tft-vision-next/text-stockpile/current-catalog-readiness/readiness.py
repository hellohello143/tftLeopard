"""Historical source-bound readiness of separate current-TFT metadata archives, no entity reads."""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import re
import sqlite3

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OBS_PATH=HERE/"OFFICIAL-OBSERVATIONS.json"
CORE=("champion","trait","item","augments","encounters","queues","unlockable","stage-round-data")
HASH=re.compile(r"[0-9a-f]{64}")
CDN=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
TOKEN=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}")
URLS=("https://developer.riotgames.com/docs/tft",
      "https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/",
      "https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/",
      "https://ddragon.leagueoflegends.com/api/versions.json",
      "https://ddragon.leagueoflegends.com/realms/na.json",
      "https://ddragon.leagueoflegends.com/cdn/languages.json")
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(x):return type(x)is str and HASH.fullmatch(x)is not None
def token(x):return type(x)is str and TOKEN.fullmatch(x)is not None
def canonical_sha(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def read_json(path,limit=1_000_000):
    with Path(path).open("rb") as f:raw=f.read(limit+1)
    require(len(raw)<=limit,"metadata file exceeds bounds")
    def pairs(x):
        d=dict(x);require(len(d)==len(x),"duplicate metadata key");return d
    return json.loads(raw,object_pairs_hook=pairs),hashlib.sha256(raw).hexdigest()

def observations(path=OBS_PATH):
    d,h=read_json(path)
    require(type(d)is dict and set(d)=={"schema_version","records"} and d["schema_version"]==1 and
            type(d["records"])is list and len(d["records"])==len(URLS),"invalid official observation metadata")
    by={}
    for s in d["records"]:
        require(type(s)is dict and set(s)=={"url","scope","observed_utc","facts","canonical_observed_json_sha256","checksum_basis"},"invalid official observation record")
        require(s["url"] in URLS and s["url"] not in by and digest(s["canonical_observed_json_sha256"]) and isinstance(s["facts"],dict),"invalid official source/digest")
        # First three records hash only their selected structured facts; latter three hash
        # the complete parsed official JSON shown by the web source. Do not claim raw HTTP checksums.
        if s["url"] in URLS[:3]:
            require(canonical_sha(s["facts"])==s["canonical_observed_json_sha256"],"official fact representation changed")
        by[s["url"]]=s
    require(set(by)==set(URLS),"missing official observation source")
    return by,h

def authorizer(action,table,col,db,ctx):
    if action==sqlite3.SQLITE_SELECT:return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_READ and db=="main" and ctx is None and table=="version_catalog" and col in {"version","ordinal","list_sha256"}:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY

def version_list(db,observed):
    try:
        p=Path(db).resolve()
        if not p.is_file():return {"status":"local_version_catalog_missing"}
        with contextlib.closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=1)) as c:
            c.execute("PRAGMA trusted_schema=OFF");c.execute("PRAGMA query_only=ON");c.set_authorizer(authorizer)
            rows=c.execute("SELECT version,ordinal,list_sha256 FROM version_catalog ORDER BY ordinal LIMIT 2001").fetchall()
        require(1<=len(rows)<=2000,"invalid version catalog size")
        require(all(type(v)is str and (CDN.fullmatch(v) or re.fullmatch(r"lolpatch_[0-9]+\.[0-9]+",v)) and type(i)is int and i==n and digest(h)
                    for n,(v,i,h) in enumerate(rows)),"invalid local version catalog metadata")
        versions=[v for v,_,_ in rows];hs={h for _,_,h in rows}
        require(len(versions)==len(set(versions)) and len(hs)==1,"inconsistent version catalog")
        canon=canonical_sha(versions)
        same=(canon==observed["canonical_observed_json_sha256"] and len(versions)==observed["facts"]["count"])
        return {"status":"canonical_observation_matches_local_list" if same else "local_and_observed_list_differ",
                "local_count":len(versions),"local_first_version":versions[0],"local_canonical_list_sha256":canon,
                "local_declared_response_sha256":next(iter(hs))}
    except (OSError,sqlite3.Error,ValueError):return {"status":"local_version_catalog_invalid_or_unavailable"}

def snapshot_metadata(root,version,locale):
    # Read only published manifest metadata from two separate first-party archives.
    root=Path(root)
    ref,refhash=read_json(root/"tft-intelligence/reference/riot_static/manifest.json")
    items,itemhash=read_json(root/"tft-intelligence/workstreams/items/items_manifest.json")
    require(type(ref.get("sources"))is list and len(ref["sources"])<=128 and
            type(items.get("sources"))is list and len(items["sources"])<=128,"invalid local source manifests")
    rows=[]
    for k in CORE:
        endpoint=f"https://ddragon.leagueoflegends.com/cdn/{version}/data/{locale}/tft-{k}.json"
        if k=="item":
            matches=[s for s in items["sources"] if s.get("url")==endpoint and s.get("source_id")=="dd:"+version]
            snap=None
            if len(matches)==1:
                x=matches[0]
                if x.get("locale")==locale and x.get("version_path")==version and digest(x.get("raw_sha256")) and type(x.get("bytes"))is int and 0<x["bytes"]<=10_000_000 and token(x.get("source_version_field")):
                    snap={"response_sha256":x["raw_sha256"],"bytes":x["bytes"],"provider_reported_version":x["source_version_field"],"archive":"items_manifest"}
        else:
            matches=[s for s in ref["sources"] if s.get("url")==endpoint and s.get("kind")==k]
            snap=None
            if len(matches)==1:
                x=matches[0]
                if x.get("cdn_version")==version and token(x.get("provider_reported_version")) and digest(x.get("sha256")) and type(x.get("bytes"))is int and 0<x["bytes"]<=10_000_000 and type(x.get("rows"))is int and x["rows"]>0:
                    snap={"response_sha256":x["sha256"],"bytes":x["bytes"],"provider_reported_version":x["provider_reported_version"],"archive":"riot_static_manifest","declared_key_rows":x["rows"]}
        rows.append({"kind":k,"official_endpoint":endpoint,"status":"recorded_response_metadata_present" if snap else "missing_ambiguous_or_invalid_exact_metadata","snapshot":snap})
    return rows,{"riot_static_manifest_sha256":refhash,"items_manifest_sha256":itemhash}

def audit(root,db,scope,obs_path=OBS_PATH):
    require(type(scope)is dict and set(scope)=={"marketing_patch","set_id","channel","platform","region","locale","queue","cdn_version","client_build"},"scope shape")
    require(all(token(scope[k]) for k in scope if k not in ("client_build","cdn_version")) and type(scope["cdn_version"])is str and CDN.fullmatch(scope["cdn_version"]),"invalid scope")
    require(scope["client_build"] is None or token(scope["client_build"]),"invalid client build declaration")
    obs,obs_sha=observations(obs_path)
    docs,patch,index,versions,realm,langs=[obs[u] for u in URLS]
    facts=patch["facts"];generic=versions["facts"]
    reasons=[]
    if scope["channel"]!="live_global" or scope["platform"]!="pc" or scope["region"] not in ("NA","global"):
        reasons.append("requested_channel_platform_region_not_supported")
    if scope["marketing_patch"]!=facts["marketing_patch"] or scope["marketing_patch"]!=index["facts"]["latest_listed_marketing_patch"] or scope["set_id"]!="19":
        reasons.append("requested_marketing_scope_not_exact_observed_scope")
    if scope["locale"]!="en_US":reasons.append("requested_locale_not_exact_archived_locale")
    if scope["cdn_version"]!=generic["first_version"]:reasons.append("requested_cdn_is_not_observed_generic_first_version")
    if scope["region"]!="NA":reasons.append("no_global_regional_client_mapping")
    if scope["locale"] in docs["facts"]["removed_locales"]:reasons.append("locale_removed_in_tft_unreal_exports")
    if scope["queue"].lower() in ("unknown","all","any","none","placeholder","pbe","cn","mobile"):
        reasons.append("queue_scope_not_explicit")
    versions_read=version_list(db,versions)
    if versions_read["status"]!="canonical_observation_matches_local_list":reasons.append("local_and_observed_generic_version_list_not_confirmed_equal")
    snaps,manifest_hashes=snapshot_metadata(root,scope["cdn_version"],scope["locale"])
    present=sum(r["snapshot"] is not None for r in snaps)
    if present!=len(CORE):reasons.append("exact_core_response_metadata_incomplete")
    # Even a full metadata archive has no audited PC build, regional rollout, queue membership or hotfix binding.
    reasons.extend(["tft_client_build_not_verified","set_queue_membership_not_verified","post_hotfix_snapshot_mapping_not_verified"])
    if scope["client_build"] is None:reasons.append("client_build_declaration_not_supplied")
    return {"schema_version":1,"status":"metadata_readiness_only_not_exact_game_build_resolved","requested_scope":scope,
            "official_observation_manifest_sha256":obs_sha,"official_observed_marketing_patch":facts["marketing_patch"],
            "official_observed_mid_patch_date":facts["mid_patch_update_date"],"official_observation_utc":patch["observed_utc"],
            "generic_latest_cdn_label":generic["first_version"],"generic_na_realm_cdn_label":realm["facts"]["v"],
            "generic_na_realm_has_explicit_tft_key":realm["facts"]["explicit_tft_key_present"],
            "generic_language_list_is_not_tft_locale_manifest":True,"version_labels_not_interchangeable":True,
            "version_catalog":versions_read,"archive_manifest_pins":manifest_hashes,"exact_response_metadata_count":present,
            "required_core_metadata_count":len(CORE),"snapshots":snaps,"unresolved_reasons":reasons,
            "raw_response_bytes_revalidated":False,"entity_payload_rows_read":0,
            "verified_game_build":None,"set_queue_membership_verified":False,"post_hotfix_mapping_verified":False,
            "global_pc_build_verified":False,"rights_verified":False}

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root",type=Path,default=ROOT)
    a.add_argument("--version-db",type=Path)
    a.add_argument("--marketing-patch",required=True);a.add_argument("--set-id",required=True)
    a.add_argument("--channel",required=True);a.add_argument("--platform",required=True);a.add_argument("--region",required=True)
    a.add_argument("--locale",required=True);a.add_argument("--queue",required=True);a.add_argument("--cdn-version",required=True)
    a.add_argument("--client-build")
    q=a.parse_args()
    try:
        scope={k:getattr(q,k) for k in ("marketing_patch","set_id","channel","platform","region","locale","queue","cdn_version","client_build")}
        print(json.dumps(audit(q.root,q.version_db or q.root/"tft-vision-next/text-stockpile/riot-static.sqlite",scope),indent=2))
    except (ValueError,TypeError,KeyError,OSError,RecursionError):a.exit(2,"invalid or unavailable metadata; no partial result\n")
