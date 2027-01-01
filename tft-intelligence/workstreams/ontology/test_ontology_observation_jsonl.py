"""Exercise ontology's actual CLI JSONL intake with generated observations."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
GOLD={"segment":"generated-segment","pov":"slot-1","synthetic":True,
      "evidence":["fixture:generated"],"method":"hud","status":"observed",
      "subject":"slot-1","id":"before","field":"economy.gold","at_ms":1000,
      "evidence_until_ms":1000,"available_ms":1000,"value":20}
SCALAR=json.dumps({**GOLD,"id":"candidate"},separators=(",",":"))
MAP=json.dumps({**GOLD,"id":"candidate","field":"rules_event.unknown_payload",
                "value":{"nested":[{"count":1}]}},separators=(",",":"))


class ObservationJsonl(unittest.TestCase):
    def invoke(self,op,bundle):
        with tempfile.TemporaryDirectory() as scratch:
            path=Path(scratch)/"source.jsonl"
            path.write_text(bundle,encoding="utf8")
            args=[sys.executable,"-B",str(HERE/"ontology.py"),op,str(path)]
            if op=="history":
                args+=["--segment","generated-segment","--pov","slot-1",
                       "--cutoff-ms","1000","--include-synthetic"]
            return subprocess.run(args,capture_output=True,text=True,check=False)

    def assert_batch_rejected(self,candidate,diagnostic):
        bundle=json.dumps(GOLD)+"\n\n"+candidate+"\n"
        for operation in ("validate","history"):
            with self.subTest(operation=operation):
                run=self.invoke(operation,bundle)
                self.assertEqual(run.returncode,1,run)
                self.assertEqual(run.stdout,"")
                self.assertIn("line 3",run.stderr)
                self.assertIn(diagnostic,run.stderr)
                self.assertNotIn("Traceback",run.stderr)

    def test_duplicate_decision_value_and_time(self):
        for raw in (SCALAR.replace('"value":20','"value":20,"value":99'),
                    SCALAR.replace('"available_ms":1000','"available_ms":2000,"available_ms":1000')):
            with self.subTest(raw=raw):
                self.assert_batch_rejected(raw,"duplicate JSON object key")

    def test_duplicate_structured_values(self):
        for keys in ('"count":1,"count":2','"count":1,"co\\u0075nt":2'):
            with self.subTest(keys=keys):
                self.assert_batch_rejected(MAP.replace('"count":1',keys),"duplicate JSON object key")

    def test_nonfinite_structured_values(self):
        for token in ("NaN","Infinity","-Infinity","1e999","-1e999"):
            with self.subTest(token=token):
                self.assert_batch_rejected(MAP.replace('"count":1','"count":'+token),"nonfinite JSON number")

    def test_preserve_finite_structured_and_scalar_values(self):
        control=MAP.replace('"count":1','"count":1e308,"name":"漢字","some":[0,0.125,false,null]')
        bundle=json.dumps(GOLD)+"\n\n"+control+"\n"
        result=self.invoke("validate",bundle)
        self.assertEqual(result.returncode,0,result)
        self.assertEqual(json.loads(result.stdout),{"records":2,"errors":[]})
        result=self.invoke("history",bundle)
        self.assertEqual(result.returncode,0,result)
        self.assertEqual([json.loads(line) for line in result.stdout.splitlines()],
                         [GOLD,json.loads(control)])
