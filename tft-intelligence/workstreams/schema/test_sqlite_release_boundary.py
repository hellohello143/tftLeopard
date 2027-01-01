from pathlib import Path
import tempfile
import unittest
from checks import Invalid,parse,validate
from tftdb import build

class SQLiteReleaseBoundary(unittest.TestCase):
    def fixture(self):return parse(Path(__file__).parent/'example/release.json')
    def test_integer_boundary(self):
        d=self.fixture()
        d['participants'][0]['seat']=(1<<63)-1
        with tempfile.TemporaryDirectory() as td:build(d,Path(td)/'max.sqlite')
        d['participants'][0]['seat']+=1
        with self.assertRaisesRegex(Invalid,'participants.*seat.*SQLite INTEGER'):validate(d)
    def test_fact_payload_nested_overflow(self):
        d=self.fixture()
        next(x for x in d['facts'] if x['status']=='known')['value']={'nested':[1e400]}
        with self.assertRaisesRegex(Invalid,r'facts.*value.*finite JSON'):validate(d)
if __name__=='__main__':unittest.main()
