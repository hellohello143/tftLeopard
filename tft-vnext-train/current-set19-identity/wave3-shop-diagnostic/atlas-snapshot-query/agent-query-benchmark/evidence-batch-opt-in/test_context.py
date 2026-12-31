import copy,json,sqlite3,tempfile,unittest
from pathlib import Path
from context import EvidenceContext,sha,SNAP
from snapshot import Builder,build,read_db,evidence,ident,validate
from compare import exact
ATLAS=SNAP.parents[2]/'still-evidence-atlas'
def fixture():
 return json.loads((ATLAS/'generated-fixture.json').read_text())
def make_private():
 b=Builder(private=True,label='generated private guard fixture only')
 s=b.still(sha='a'*64,locator='generated-no-source-media',group_key='private-generated-metadata',width=100,height=100)
 sub=b.subject(s,'shop_slot','indexed-slot-1');ev=b.evidence(s,'review_note','generated','unknown')
 b.claim(s,sub,'slot.occupied','manual_label','unknown','unknown',reviewer=ident('reviewer','generated'),evidence=[ev])
 return b.finish()
class TestContext(unittest.TestCase):
 def test_generated_full_evidence_parity_including_candidates(self):
  d=fixture()
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'generated.sqlite';build(d,p)
   base=read_db(p)
   with EvidenceContext(p,sha(p)) as ctx:
    for c in base['claims']:self.assertTrue(exact(evidence(base,c['id']),ctx.lookup(c['id'])))
    with self.assertRaises(ValueError):ctx.lookup('missing-claim')
    key=base['claims'][0]['id'];r=ctx.lookup(key);r['claim']['note']='mutated'
    self.assertTrue(exact(evidence(base,key),ctx.lookup(key)))
   with self.assertRaises(ValueError):ctx.lookup(key)
 def test_file_hash_and_validated_content_tamper(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'generated.sqlite';build(fixture(),p);old=sha(p)
   with sqlite3.connect(p) as c:
    c.execute('DROP TRIGGER sealed_release_meta_update')
    c.execute("UPDATE release_meta SET value='invalid' WHERE key='release_sha256'")
   with self.assertRaises(ValueError):EvidenceContext(p,old)
   with self.assertRaises(ValueError):EvidenceContext(p,sha(p))
   with self.assertRaises(ValueError):read_db(p)
 def test_private_scope_and_cross_read_no_stale_claim(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'private.sqlite';q=Path(t)/'generated.sqlite'
   private=make_private();build(private,p,private=True);build(fixture(),q)
   k=private['claims'][0]['id']
   with self.assertRaises(ValueError):EvidenceContext(p,sha(p))
   with EvidenceContext(p,sha(p),private_local=True) as ctx:self.assertEqual(ctx.lookup(k)['claim']['status'],'unknown')
   with EvidenceContext(q,sha(q)) as ctx:
    with self.assertRaises(ValueError):ctx.lookup(k)
   with self.assertRaises(ValueError):EvidenceContext(q,sha(p))
 def test_duplicate_source_rejected_before_database(self):
  d=fixture();r=copy.deepcopy(d['sources'][0]);d['sources'].append(r)
  with self.assertRaises(ValueError):validate(d)
 def test_missing_and_journal_sidecar_fail(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'generated.sqlite'
   with self.assertRaises(ValueError):EvidenceContext(p,'0'*64)
   build(fixture(),p);side=Path(str(p)+'-wal');side.write_bytes(b'generated-invalid-wal')
   with self.assertRaises(ValueError):EvidenceContext(p,sha(p))
