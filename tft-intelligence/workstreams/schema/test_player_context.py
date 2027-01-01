import unittest,tempfile
from pathlib import Path
from checks import parse,validate,Invalid
from tftdb import build,open_db,state,timeline,evidence
from agent_query import dispatch
D=Path(__file__).resolve().parent

class PlayerContext(unittest.TestCase):
    def setUp(self):
        self.d=parse(D/"example/release.json")
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
    def db(self):
        p=Path(self.tmp.name)/"release.sqlite"
        build(self.d,p);db=open_db(p);self.addCleanup(db.close);return db
    def test_player_view_cannot_target_observer(self):
        self.d["participants"][1]["role"]="observer"
        with self.assertRaisesRegex(Invalid,"player view requires player POV"):validate(self.d)
    def test_pov_fact_and_event_must_be_player_even_with_indirect_evidence(self):
        # Retrospective observer content is valid; create a direct or derived POV
        # claim not depending on a player-view segment to exercise the claim guard.
        self.d["participants"][1]["role"]="observer"
        self.d["segments"][1]["view"]="broadcast"
        for f in self.d["facts"]:
            if f["pov_id"]=="pB":f["access"]="retrospective"
        validate(self.d)
        self.d["facts"].append(dict(self.d["facts"][6],id="obs-derived",pov_id="pB"))
        # Direct observed link suffices for validation and reaches role check.
        self.d["facts"][-1]["mode"]="observed"
        self.d["fact_evidence"].append(dict(self.d["fact_evidence"][0],id="obs-fact-link",fact_id="obs-derived"))
        with self.assertRaisesRegex(Invalid,"decision claim requires player POV"):validate(self.d)
        self.d["facts"].pop();self.d["fact_evidence"].pop()
        self.d["events"].append(dict(self.d["events"][0],id="obs-event",pov_id="pB"))
        self.d["event_evidence"].append(dict(self.d["event_evidence"][0],id="obs-event-link",event_id="obs-event"))
        with self.assertRaisesRegex(Invalid,"decision claim requires player POV"):validate(self.d)
    def test_observer_research_retained_player_decision_unchanged(self):
        self.d["participants"][1]["role"]="observer"
        self.d["segments"][1]["view"]="broadcast"
        for f in self.d["facts"]:
            if f["pov_id"]=="pB":f["access"]="retrospective"
        db=self.db()
        with self.assertRaisesRegex(Invalid,"unknown game or player POV"):state(db,"game-A","pB",300)
        with self.assertRaisesRegex(Invalid,"unknown game or player POV"):timeline(db,"game-A","pB",300)
        with self.assertRaisesRegex(Invalid,"unknown game or player POV"):
            dispatch(db,{"name":"state_at","arguments":{"at_ms":300}},"decision","game-A","pB",300)
        self.assertEqual(evidence(db,"fact","gold-b")["fact_chain"],["gold-b"])
        self.assertTrue(state(db,"game-A","pA",100)["fields"])
        self.assertEqual(len(timeline(db,"game-A","pA",200)),1)

if __name__=="__main__":unittest.main()
