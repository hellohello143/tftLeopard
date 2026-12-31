import tempfile
import unittest
from pathlib import Path
from checks import Invalid,parse
from tftdb import build, open_db
from agent_query import dispatch,registry
D=Path(__file__).resolve().parent
class AgentQueries(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "synthetic.sqlite"
        build(parse(D / "example/release.json"), path)
        self.db = open_db(path)
        self.addCleanup(self.db.close)

    def call(self,name,args):return dispatch(self.db,{"name":name,"arguments":args},"decision","game-A","pA",200)
    def test_registry(self):self.assertEqual(parse(D/"agent-tools.json"),registry())
    def test_backtest(self):self.assertTrue(self.call("state_at",{"at_ms":100})["fields"]);self.assertEqual(len(self.call("events_to",{"at_ms":200})),1)
    def test_no_hindsight_ops(self):
        for op,args in [("describe_release",{}),("trace_evidence",{"kind":"fact","id":"place"})]:
            with self.assertRaises(Invalid):self.call(op,args)
    def test_no_pov_override(self):
        with self.assertRaises(Invalid):self.call("state_at",{"at_ms":100,"pov":"pB"})
    def test_no_future(self):
        with self.assertRaises(Invalid):self.call("state_at",{"at_ms":201})
    def test_unknown_operation(self):
        with self.assertRaises(Invalid):self.call("sql",{"query":"select 1"})
    def test_research_authorized(self):self.assertEqual(dispatch(self.db,{"name":"describe_release","arguments":{}},"research")["tables"]["facts"],8)
if __name__=="__main__":unittest.main()

