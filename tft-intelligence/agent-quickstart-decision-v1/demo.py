"""Generated decision-time demonstration; no real records or external access."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCHEMA = Path("tft-intelligence/workstreams/schema")
NAMES = ("agent_query.py", "tftdb.py", "contract.py", "checks.py", "example/release.json")
BASELINE = "506fcf3b9b965cd1735689d186e4ef0faf152290"

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def snapshot(root, target):
    manifest = json.loads((HERE / "PINS.json").read_text())
    require(manifest["baseline_commit"] == BASELINE, "wrong baseline")
    names = {str(SCHEMA / name) for name in NAMES}
    require(set(manifest["pins"]) == names, "wrong dependency scope")
    for name in sorted(names):
        p = Path(root) / name
        require(not any((Path(root) / Path(*name.split("/")[:i])).is_symlink()
                        for i in range(1, len(name.split("/")) + 1)), "symlinked dependency")
        pin = manifest["pins"][name]
        require(type(pin["bytes"]) is int and 0 < pin["bytes"] <= 200000, "pin size bound")
        with p.open("rb") as f:
            b = f.read(pin["bytes"] + 1)
        require(len(b) == pin["bytes"] and hashlib.sha256(b).hexdigest() == pin["sha256"]
                and hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest() == pin["git_blob_sha1"],
                "dependency pin mismatch: " + name)
        q = target / name
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_bytes(b)

def run(root=ROOT):
    with tempfile.TemporaryDirectory(prefix="tft-generated-decision-") as d:
        w = Path(d)
        snapshot(root, w)
        scripts = w / SCHEMA
        db = w / "generated.sqlite"
        subprocess.run([sys.executable, "-E", "-s", "-B", str(scripts/"tftdb.py"), "demo", str(db)],
                       cwd=w, capture_output=True, check=True, timeout=20)
        # Private verified snapshot; ignore inherited Python environment and user packages.
        cmd = [sys.executable, "-E", "-s", "-B", str(scripts/"agent_query.py"),
               "--db", str(db), "--game", "game-A", "--pov", "pA", "--cutoff", "200"]
        def call(op, args, expected_error=None):
            p = subprocess.run(cmd, input=json.dumps({"name":op, "arguments":args}), text=True,
                               capture_output=True, cwd=w, timeout=20)
            if expected_error is not None:
                require(p.returncode == 2 and not p.stdout and json.loads(p.stderr)["error"] == expected_error,
                        "expected refusal")
                return None
            require(p.returncode == 0, "query failed")
            return json.loads(p.stdout)["result"]
        a = call("state_at", {"at_ms":100})
        gold = next(f for f in a["fields"] if f["field"] == "economy.gold")
        require(a["view"] == "decision_time" and a["pov_id"] == "pA"
                and gold["disagreement"] and {c["value"] for c in gold["claims"]} == {1,10}, "state mismatch")
        early = call("events_to", {"at_ms":199})
        late = call("events_to", {"at_ms":200})
        require(not early and len(late) == 1 and late[0]["available_ms"] == 200, "timeline mismatch")
        for op in ("state_at", "events_to"):
            call(op, {"at_ms":201}, "outside host-bound cutoff")
        call("describe_release", {}, "research tools blocked in decision mode")
        call("state_at", {"at_ms":100, "pov":"pB"}, "bad arguments")
        return {"schema":"tft-generated-decision-quickstart/1", "verified_dependencies":len(NAMES),
                "conflicting_gold_claims_retained":len(gold["claims"]), "events_before_availability":len(early),
                "events_at_availability":len(late), "refused_requests":4,
                "generated_only":True, "actual_gameplay_qualified":False}

if __name__ == "__main__":
    try:
        print(json.dumps(run(), indent=2))
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as e:
        print("Generated demo failed: " + str(e), file=sys.stderr)
        sys.exit(2)
