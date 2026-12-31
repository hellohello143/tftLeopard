"""Opt-in single read, validated evidence index. No persistent cache or default change."""
from __future__ import annotations
import collections,copy,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SNAP=HERE.parents[1]
sys.path.insert(0,str(SNAP))
from snapshot import read_db,validate,snapshot
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class EvidenceContext:
 def __init__(self,path,expected_sha256,*,private_local=False):
  p=Path(path).resolve()
  if not p.is_file() or type(expected_sha256) is not str or len(expected_sha256)!=64:raise ValueError('explicit existing DB and expected digest required')
  def guard():
   if any(Path(str(p)+s).exists() for s in ('-wal','-shm','-journal')):raise ValueError('immutable standalone SQLite required')
   if sha(p)!=expected_sha256:raise ValueError('exact database digest mismatch')
  guard()
  # Read existing scope gate, release-content digest, SQL integrity/foreign keys, schema verification.
  self._d=read_db(p,private=private_local)
  guard()
  self._ix=validate(self._d)
  self._policy={r['source_id']:r for r in self._d['source_policy']}
  self._groups={r['group_id']:r for r in self._d['group_context']}
  self._links=collections.defaultdict(list);self._cands=collections.defaultdict(list);self._rels=collections.defaultdict(list)
  for l in self._d['claim_evidence']:self._links[l['claim_id']].append(self._ix['evidence'][l['evidence_id']])
  for r in self._d['candidates']:self._cands[r['claim_id']].append(r)
  for v in self._cands.values():v.sort(key=lambda r:r['rank'])
  for r in self._d['claim_relations']:
   self._rels[r['left_claim_id']].append(r)
   if r['right_claim_id']!=r['left_claim_id']:self._rels[r['right_claim_id']].append(r)
  self._context_open=True
 def _require_open(self):
  if not self._context_open:raise ValueError('evidence context closed; new verified read required')
 def query_snapshot(self,source_sha):
  self._require_open()
  # Existing snapshot adapter stays exact; only claim-level evidence lookup replaced.
  return snapshot(self._d,source_sha)
 def lookup(self,claim_id):
  self._require_open();ix=self._ix
  c=ix['claims'].get(claim_id)
  if c is None:raise ValueError('unknown claim')
  s=ix['stills'][c['still_id']];sub=ix['subjects'][c['subject_id']];source=ix['sources'][s['source_id']]
  ca=self._cands.get(c['id'],[]);roster={}
  for k in [c['catalog_entry_id']]+[r['catalog_entry_id'] for r in ca]:
   if k is not None:
    entry=ix['catalog_entries'][k];cat=ix['catalogs'][entry['catalog_id']]
    roster[k]={'entry':entry,'catalog':cat,'reference_source':ix['sources'][cat['source_id']],'patch_reference':ix['patches'][cat['patch_id']]}
  # Exact prior shape, ordering, contributors and reference semantics; no source bytes.
  # Defensive copy avoids caller altering any later same-read lookup.
  return copy.deepcopy({'claim':c,'subject':sub,'still':s,'source':source,'source_policy':self._policy[source['id']],
   'source_group':{'split_group':ix['split_groups'][s['group_id']],'context':self._groups[s['group_id']]},
   'evidence':self._links.get(c['id'],[]),'candidates':ca,'roster_refs':roster,'run':ix['runs'].get(c['run_id']),'related':self._rels.get(c['id'],[])})
 def close(self):
  self._context_open=False
  self._d=None;self._ix=None;self._policy=None;self._groups=None;self._links=None;self._cands=None;self._rels=None
 def __enter__(self):self._require_open();return self
 def __exit__(self,*args):self.close()
