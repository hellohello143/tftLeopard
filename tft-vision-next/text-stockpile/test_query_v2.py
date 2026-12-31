"""Generated standalone terminal exports only, no real data."""
import json,sqlite3,tempfile,unittest,hashlib,subprocess,sys
from pathlib import Path
from query_v2 import CORPORA,catalogs,connect,terminal_rows,coverage
DDL='''CREATE TABLE corpora(corpus TEXT PRIMARY KEY,version INT,sha256 TEXT,metadata_sha256 TEXT,license_declared TEXT);
CREATE TABLE completed_corpora(corpus TEXT PRIMARY KEY);
CREATE TABLE match_rows(corpus TEXT,group_no INT,placement_raw INTEGER,payload_sha TEXT,payload TEXT,PRIMARY KEY(corpus,group_no,placement_raw,payload_sha));
CREATE TABLE origins(corpus TEXT,group_no INT,placement_raw INTEGER,payload_sha TEXT,file TEXT,record_no INTEGER,PRIMARY KEY(corpus,file,record_no));
CREATE TABLE source_files(corpus TEXT,file TEXT,member_sha256 TEXT,rows_read INT,rows_accepted INT,rows_rejected INT,PRIMARY KEY(corpus,file));
CREATE INDEX row_group ON origins(corpus,group_no,placement_raw,payload_sha);'''
def make(root,corpus):
 p=root/CORPORA[corpus]['file'];c=sqlite3.connect(p);c.executescript(DDL);c.execute('INSERT INTO corpora VALUES(?,?,?,?,?)',(corpus,2,'a'*64,'b'*64,'fixture-license'));c.execute('INSERT INTO completed_corpora VALUES(?)',(corpus,));c.execute('INSERT INTO source_files VALUES(?,?,?,?,?,?)',(corpus,'PRIVATE_FILE.csv','c'*64,40,40,0));counter=0
 def payload(i):
  if corpus=='ranked2020':return {'traits_raw':{'TraitExact':2},'units_raw':{'UnitExact':{'star_raw':1,'items_raw':[]}},**({'level':0}if i==1 else {'level':None}if i==2 else {}),'gameDuration':0}
  if corpus=='ranked2022':return {'traits_raw':{'Set8_Exact':2},'unit_values_raw':{}if i==2 else {'TFT8_Exact':2},'zero_fields':['TFT8_Exact']if i==2 else [],'region_from_source_file':'kr'if i==1 else 'na','client_build_from_source_file':'13.1'if i==1 else '13.2'}
  if corpus=='set4_2021':return {'level':0 if i==1 else 1,'units_raw':[],'traits_raw':[],'patch_version':'10.25','gold_left':None}
  return {'level':5 if i==1 else 6,'units_raw':[],'traits_raw':[],'augments_raw':[]}
 def add(g,pl,obj):
  nonlocal counter
  raw=json.dumps(obj,sort_keys=True,separators=(',',':'));h=hashlib.sha256(raw.encode()).hexdigest();c.execute('INSERT INTO match_rows VALUES(?,?,?,?,?)',(corpus,g,pl,h,raw));counter+=1;c.execute('INSERT INTO origins VALUES(?,?,?,?,?,?)',(corpus,g,pl,h,'PRIVATE_FILE.csv',counter))
 for i in range(1,9):add(1,i,payload(i))
 for i in (1,2):add(2,i,payload(i))
 add(3,1,payload(1));add(3,1,payload(2))
 # Exactly eight unique values but illegal fractional placement, so fail complete-only.
 for i in (1,1.5,3,4,5,6,7,8):add(4,i,payload(i))
 add(5,1,payload(1));add(5,None,payload(2))
 c.commit();c.close();return p
class Tests(unittest.TestCase):
 def setUp(self):self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);self.p={x:make(self.root,x)for x in CORPORA}
 def tearDown(self):self.t.cleanup()
 def test_catalogs_all_four_metadata_and_caps(self):
  out=catalogs(self.root);self.assertEqual(len(out['catalogs']),4);self.assertTrue(all(x['status']=='completed'for x in out['catalogs']));s=json.dumps(out);self.assertNotIn('PRIVATE_FILE',s);self.assertEqual([x['corpus']for x in catalogs(self.root,requires='build')['catalogs']],['ranked2022'])
 def test_complete_only_deterministic_and_conflict(self):
  with connect(self.p['ranked2020'])as c:
   a=terminal_rows(c,'ranked2020',action='ranked',placement=1,limit=20);self.assertEqual([r['provisional_group_no']for r in a['rows']],[1,2,4]);b=terminal_rows(c,'ranked2020',action='ranked',placement=1,limit=20,complete_only=True);self.assertEqual([r['provisional_group_no']for r in b['rows']],[1]);self.assertTrue(b['rows'][0]['group']['complete_legal_1_to_8']);self.assertFalse(a['rows'][-1]['group']['complete_legal_1_to_8']);self.assertEqual(b,terminal_rows(c,'ranked2020',action='ranked',placement=1,limit=20,complete_only=True));self.assertEqual(terminal_rows(c,'ranked2020',action='ranked',placement=1,limit=1,offset=1)['rows'][0]['provisional_group_no'],2)
 def test_game_conflicts_explicit_and_no_raw_locator(self):
  with connect(self.p['ranked2020'])as c:
   a=terminal_rows(c,'ranked2020',action='game',group=3);self.assertEqual(len(a['rows']),2);self.assertTrue(all(r['group']['has_conflict']for r in a['rows']));self.assertEqual(a['rows'][0]['provenance']['member_digests'][0]['member_sha256'],'c'*64);self.assertNotIn('PRIVATE_FILE',json.dumps(a));self.assertNotIn('record_no',json.dumps(a));self.assertFalse(a['rows'][0]['decision_time_available']);self.assertEqual(terminal_rows(c,'ranked2020',action='game',group=3,complete_only=True)['rows'],[])
 def test_capability_scope_filters_exact_only(self):
  with connect(self.p['ranked2022'])as c:
   r=terminal_rows(c,'ranked2022',action='ranked',placement=1,region='kr',build='13.1',revision=2,complete_only=True);self.assertEqual(len(r['rows']),1);self.assertEqual(r['scope_filter']['region_scope'],'source_filename_raw_only');self.assertEqual(terminal_rows(c,'ranked2022',action='ranked',placement=1,region='KR',build='13.1')['rows'],[])
   with self.assertRaises(ValueError):terminal_rows(c,'ranked2022',action='ranked',placement=1,patch='13.1')
   with self.assertRaises(ValueError):terminal_rows(c,'ranked2022',action='ranked',placement=1,revision=3)
  with connect(self.p['set4_2021'])as c:
   r=terminal_rows(c,'set4_2021',action='ranked',placement=1,region='EUW',patch='10.25',complete_only=True);self.assertEqual(len(r['rows']),1);self.assertEqual(r['scope_filter']['region_scope'],'publisher_declared_corpus_scope_not_verified_match_region')
  with connect(self.p['set65_2022'])as c:
   with self.assertRaises(ValueError):terminal_rows(c,'set65_2022',action='ranked',placement=1,region='kr')
 def test_coverage_missing_null_zero_empty(self):
  with connect(self.p['ranked2020'])as c:
   r=coverage(c,'ranked2020',['level','units_raw'],limit=8,complete_only=True);self.assertEqual(r['deterministic_sample_rows'],8);self.assertEqual(r['field_presence']['level']['explicit_numeric_zero'],1);self.assertEqual(r['field_presence']['level']['null'],1);self.assertEqual(r['field_presence']['level']['missing'],6);self.assertEqual(r['field_presence']['units_raw']['other_present'],8)
   with self.assertRaises(ValueError):coverage(c,'ranked2020',['unknown'])
  with connect(self.p['set65_2022'])as c:
   self.assertEqual(coverage(c,'set65_2022',['units_raw'],limit=8,complete_only=True)['field_presence']['units_raw']['empty_list'],8)
 def test_exact_namespace_no_like_or_cross_set(self):
  with connect(self.p['ranked2020'])as c:
   self.assertEqual(len(terminal_rows(c,'ranked2020',action='ranked',placement=1,entity_kind='unit',entity_id='UnitExact',complete_only=True)['rows']),1);self.assertEqual(terminal_rows(c,'ranked2020',action='ranked',placement=1,entity_kind='unit',entity_id='Unit')['rows'],[])
  with connect(self.p['ranked2022'])as c:
   r=terminal_rows(c,'ranked2022',action='ranked',placement=2,entity_kind='unit',entity_id='TFT8_Exact',complete_only=True);self.assertEqual(len(r['rows']),1);self.assertEqual(r['rows'][0]['terminal_payload']['zero_fields'],['TFT8_Exact'])
   with self.assertRaises(ValueError):terminal_rows(c,'ranked2022',action='ranked',placement=1,entity_kind='unit',entity_id='Exact')
  with connect(self.p['set4_2021'])as c:
   with self.assertRaises(ValueError):terminal_rows(c,'set4_2021',action='ranked',placement=1,entity_kind='unit',entity_id='UnitExact')
 def test_read_only_and_invalid_hash(self):
  p=self.p['ranked2020'];with_write=sqlite3.connect(p);with_write.execute("UPDATE match_rows SET payload='{}' WHERE group_no=1 AND placement_raw=1");with_write.commit();with_write.close()
  with connect(p)as c:
   with self.assertRaises(sqlite3.OperationalError):c.execute('DELETE FROM match_rows')
   with self.assertRaises(ValueError):terminal_rows(c,'ranked2020',action='game',group=1)
 def test_cli_bounded_complete(self):
  p=Path(__file__).with_name('query_v2.py');out=subprocess.check_output([sys.executable,str(p),'--db',str(self.p['ranked2020']),'ranked','ranked2020','--complete-only','--limit','1'],text=True);self.assertEqual(len(json.loads(out)['rows']),1)
if __name__=='__main__':unittest.main()
