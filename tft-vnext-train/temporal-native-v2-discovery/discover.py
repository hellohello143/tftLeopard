"""List only the independent v2 native lane after checking exact source bytes."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def discover():
    doc=json.loads((HERE/"catalog.json").read_bytes())
    for relative,expected in doc["files"].items():
        p=(ROOT/relative).resolve()
        if not p.is_relative_to(ROOT) or not p.is_file():
            raise ValueError("missing or unsafe dependency: "+relative)
        raw=p.read_bytes()
        if len(raw)!=expected["bytes"] or hashlib.sha256(raw).hexdigest()!=expected["sha256"]:
            raise ValueError("source differs: "+relative)
    return {"schema_version":doc["schema_version"],"status":doc["status"],
            "base_commit":doc["base_commit"],"tools":doc["tools"],"verified_source_files":len(doc["files"]),
            "legacy_discovery_migrated":False,"actual_recognition_accuracy":None}
if __name__=="__main__":
    try:print(json.dumps(discover(),sort_keys=True))
    except (ValueError,OSError,KeyError) as exc:
        print(str(exc),file=sys.stderr);raise SystemExit(2)
