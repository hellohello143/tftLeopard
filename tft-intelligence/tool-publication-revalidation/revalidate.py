"""Non-mutating publication-state overlay for a pinned registry and caller-trusted Git tree."""
import argparse
import bisect
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
sys.path.insert(0,str(HERE.parent/"release-preflight"))
sys.path.insert(0,str(HERE.parent/"tool-discovery-v2"))
from verify_packages import trusted_tree,hexstr,require,Reject,MAX_TREE,json_data,hashes
import discover_v2 as registry

BASE_REGISTRY_PATH=registry.BASE_REGISTRY
BASE_CHECKER_PATH=registry.BASE_CHECKER
DESCRIPTORS=("tft-intelligence/tool-discovery-v2/extension.json","tft-intelligence/tool-discovery-v2/discover_v2.py")

def tree_state(tree,fold,sorted_paths,path,pin):
    parts=path.split("/")
    for i in range(1,len(parts)+1):
        p="/".join(parts[:i])
        if any(x!=p for x in fold.get(p.casefold(),[])):return "case_collision"
        e=tree.get(p)
        if e is None:continue
        if i<len(parts):
            if e["type"]!="tree" or e["mode"]!="040000":return "non_directory_ancestor"
            continue
        if e["type"]!="blob" or e["mode"] not in ("100644","100755"):return "nonregular_blob"
        if e["sha"]!=pin["git_blob_sha1"]:return "different_blob"
        if "size" in e and e["size"]!=pin["bytes"]:return "different_size"
        return "current_exact_blob"
    i=bisect.bisect_left(sorted_paths,path+"/")
    if i<len(sorted_paths) and sorted_paths[i].startswith(path+"/"):return "descendant_collision"
    return "absent"

def descriptor_pins():
    # Only the two fixed trusted descriptor texts; never an indexed tool or data file.
    out={}
    root=registry.HERE.parent.parent  # the registry implementation actually loaded
    for p in DESCRIPTORS:
        path=Path(root)/p
        if any((Path(root).joinpath(*p.split("/")[:i])).is_symlink() for i in range(1,len(p.split("/"))+1)):
            raise Reject("descriptor symlink")
        with path.open("rb") as f:b=f.read(200001)
        require(0<len(b)<=200000,"descriptor size invalid")
        out[p]=hashes(b)
    return out

def revalidate(doc,tree_doc,head,expected_tree,descriptors=None):
    """Caller must establish exact head-tree relationship and freshness independently."""
    require(hexstr(head,40) and hexstr(expected_tree,40),"exact trusted head and tree required")
    tree,fold,sorted_paths=trusted_tree(tree_doc)
    require(tree_doc["sha"]==expected_tree,"trusted tree SHA does not match expected tree")
    registry.validate(doc)
    statuses={p:tree_state(tree,fold,sorted_paths,p,pin) for p,pin in doc["pins"].items()}
    byid={t["id"]:t for t in doc["tools"]}
    memo={}
    def closure(k):
        if k not in memo:
            t=byid[k];paths=set(t["source_files"])
            for dep in t["depends_on"]:paths.update(closure(dep))
            memo[k]=paths
        return memo[k]
    rows=[]
    for k,t in byid.items():
        paths=closure(k)
        current=sum(statuses[p]=="current_exact_blob" for p in paths)
        absent=sum(statuses[p]=="absent" for p in paths)
        conflict=len(paths)-current-absent
        pending={p for p in paths if doc["pins"][p]["provenance"]=="pending_dependency"}
        prev_pending_now_present=sum(statuses[p]=="current_exact_blob" for p in pending)
        state="all_indexed_sources_current" if current==len(paths) else "stale_or_conflicting_source_pins" if conflict else "missing_source_pins"
        rows.append({"id":k,"registry_status_unchanged":t["status"],"publication_state":state,
                     "indexed_source_pins":len(paths),"current_exact_pins":current,
                     "missing_pins":absent,"stale_or_conflicting_pins":conflict,
                     "pending_pins_at_registry_baseline":len(pending),
                     "prior_pending_pins_current":prev_pending_now_present,
                     "prior_pending_publication_resolved":bool(pending and current==len(paths)),
                     "runtime_or_rights_or_accuracy_verified":False})
    descriptor_state=None
    if descriptors is not None:
        require(type(descriptors)is dict and set(descriptors)==set(DESCRIPTORS),"descriptor pins invalid")
        descriptor_state={p:tree_state(tree,fold,sorted_paths,p,pin) for p,pin in descriptors.items()}
    base_state={p:statuses[p] for p in (BASE_REGISTRY_PATH,BASE_CHECKER_PATH)}
    return {"schema_version":1,"registry_baseline_commit":doc["baseline_commit"],"caller_attested_head":head,
            "trusted_tree_sha":expected_tree,"trusted_tree_entries":len(tree),"trusted_tree_truncated":False,
            "head_tree_binding_independently_verified_by_this_tool":False,
            "local_tool_sources_checked":False,"registry_descriptors_publication":descriptor_state,
            "base_registry_publication":base_state,
            "unique_indexed_pins":len(statuses),"unique_current_exact_pins":sum(s=="current_exact_blob" for s in statuses.values()),
            "unique_missing_pins":sum(s=="absent" for s in statuses.values()),
            "unique_stale_or_conflicting_pins":sum(s not in ("current_exact_blob","absent") for s in statuses.values()),
            "tools":rows,"registry_mutated":False,"model_or_runtime_qualified":False,"publication_authorized":False}

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root",type=Path,default=ROOT)
    a.add_argument("--trusted-tree",type=Path,required=True)
    a.add_argument("--head",required=True,help="independently verified exact commit that owns the supplied tree")
    a.add_argument("--expected-tree",required=True,help="independently verified exact Git tree SHA")
    q=a.parse_args()
    try:
        with q.trusted_tree.open("rb") as f:raw=f.read(MAX_TREE+1)
        require(len(raw)<=MAX_TREE,"trusted tree too large")
        d=registry.load(q.root)
        result=revalidate(d,json_data(raw),q.head,q.expected_tree,descriptor_pins())
        print(json.dumps(result,indent=2))
    except Reject as e:a.exit(2,"revalidation refused: "+str(e)+"\n")
    except (ValueError,OSError,TypeError,KeyError,RecursionError):a.exit(2,"revalidation refused: invalid or missing input\n")
