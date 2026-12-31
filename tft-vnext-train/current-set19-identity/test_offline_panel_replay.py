"""Reuse prior generated track-contract scenarios with exact fixture files."""
import copy,json,tempfile,unittest
from pathlib import Path
from PIL import Image
import hashlib
from offline_panel_replay import Replay,query,SCHEMA
from test_panel_body_track import f,b,a
def sha(data):return hashlib.sha256(data).hexdigest()
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def ref(self,name,value,as_bytes=False):
  p=self.base/name;p.write_bytes(value if as_bytes else json.dumps(value).encode());return {'file':name,'sha256':sha(p.read_bytes())}
 def fixture(self,overrides=None,with_time=True):
  asset=self.ref('generated-asset.txt',b'previous generated track fixture sequence',True)|{'kind':'generated_fixture_sequence'}
  frames=[];index=[];previous=None
  for i in range(3):
   old=f(i);ob=b(old);im=Image.new('RGB',(1280,720),(55,65,75));im.putpixel((1279,719),(i,0,0))
   p=self.base/('frame'+str(i)+'.png');im.save(p);h=sha(p.read_bytes())
   c={'source_sha256':h,'reviewed':True,'reviewer_id':'fixture-review'}
   patch=self.ref('patch'+str(i)+'.json',c|{'patch':'19.2'})
   ctx=c|{'view':'own','phase':'planning','viewed_owner_id':'p','camera_id':'camera','segment_id':'segment','stage':'3-1','patch_evidence':patch}
   interval=c|{'previous_source_sha256':previous,'clear_continuity':True,'camera_cut':False,'roster_change':False}
   if overrides and i==1:
    ctx.update(overrides.get('context',{}));interval.update(overrides.get('interval',{}))
   crop=ob['bbox'];ch=sha(im.crop(crop).tobytes())
   body=c|{'crop_rgb_sha256':ch,'visible':True,'owner_id':'p'}
   anchors=[]
   if i==0:
    q=[40,40,60,50];z=[2,2,32,40]
    anchors=[c|{'body_id':'x','printed_name':'Sona','printed_name_verified':True,'association_verified':True,'association_kind':'unambiguous_visible_selection','name_bbox':q,'name_roi_sha256':sha(im.crop(q).tobytes()),'association_bbox':z,'association_roi_sha256':sha(im.crop(z).tobytes())}]
   g={'source_sha256':h,'frame_size':[1280,720],'view':ctx['view'],'phase':ctx['phase'],'calibration_status':'accepted','owner_alignment':'near_same_as_screen','positions':[{'observation_id':'x','status':'reviewed_point_mapped_under_calibration','anchor_kind':'reviewed_contact','point_status':'reviewed_source_pixel','deployment_rc':[0,1],'cell':{'region':'board'},'board_plane_xy':[1.,0.],'board_plane_error_bound':.02,'bbox_xyxy_px':crop}]}
   review={'source_sha256':h,'frame_size':[1280,720],'context':ctx,'interval':interval,'body_reviews':{'x':body},'selection_reviews':anchors}
   refs={'raster':{'file':p.name,'sha256':h},'native_size':[1280,720],'review':self.ref('review'+str(i)+'.json',review),'geometry':self.ref('geo'+str(i)+'.json',g)};frames.append(refs)
   index.append(c|{'pts':i,'time_base':[1,10]});previous=h
  man={'schema_version':SCHEMA,'asset':asset,'locale':'en_US','frames':frames}
  if with_time:man['timestamp_index']=self.ref('pts.json',{'asset_sha256':asset['sha256'],'basis':'generated_fixture_pts','rows':index})
  return man
 def test_explicit_times_and_noncanonical_track(self):
  o=Replay(self.fixture(),self.base).replay();self.assertEqual([r['pts']for r in o],[0,1,2]);self.assertEqual(o[0]['body_outcomes'][0]['canonical_id'],'DA_Sona19')
  for r in o[1:]:self.assertIsNone(r['body_outcomes'][0]['canonical_id']);self.assertEqual(r['body_outcomes'][0]['candidate_identity'],'DA_Sona19');self.assertFalse(r['interpolated'])
  tid=o[0]['body_outcomes'][0]['track_id'];self.assertEqual(len(query(o,track_id=tid)),3)
 def test_no_time_direct_only(self):
  o=Replay(self.fixture(with_time=False),self.base).replay();self.assertTrue(all(r['pts']is None for r in o));self.assertEqual(o[0]['body_outcomes'][0]['canonical_id'],'DA_Sona19');self.assertIsNone(o[1]['body_outcomes'][0]['candidate_identity'])
 def test_cut_or_roster_change_or_unknown_interval(self):
  for kw in ({'camera_cut':True},{'roster_change':True},{'clear_continuity':False},{'previous_source_sha256':'1'*64}):
   o=Replay(self.fixture({'interval':kw}),self.base).replay();self.assertIsNone(o[1]['body_outcomes'][0]['candidate_identity']);self.assertIsNone(o[2]['body_outcomes'][0]['candidate_identity'])
 def test_scout_or_phase_change(self):
  for kw in ({'view':'scouted'},{'phase':'combat'}):
   o=Replay(self.fixture({'context':kw}),self.base).replay();self.assertIsNone(o[1]['body_outcomes'][0]['candidate_identity'])
 def test_file_and_crop_tampering(self):
  man=self.fixture();man['frames'][1]['raster']['sha256']='0'*64
  with self.assertRaises(ValueError):Replay(man,self.base).replay()
  man=self.fixture();r=json.loads((self.base/'review0.json').read_text());r['selection_reviews'][0]['name_roi_sha256']='0'*64;man['frames'][0]['review']=self.ref('review0.json',r)
  with self.assertRaises(ValueError):Replay(man,self.base).replay()
 def test_asset_and_index_binding(self):
  man=self.fixture();man['asset']['sha256']='0'*64
  with self.assertRaises(ValueError):Replay(man,self.base)
  man=self.fixture();d=json.loads((self.base/'pts.json').read_text());d['asset_sha256']='1'*64;man['timestamp_index']=self.ref('pts.json',d)
  with self.assertRaises(ValueError):Replay(man,self.base)
 def test_query_never_interpolates_or_invents(self):
  o=Replay(self.fixture(),self.base).replay();r=query(o,source_sha256=o[1]['source_sha256']);self.assertEqual(len(r),1);self.assertEqual(r[0]['pts'],1);self.assertFalse(r[0]['interpolated'])
  with self.assertRaises(ValueError):query(o)
 def test_query_checksum_tamper(self):
  o=Replay(self.fixture(),self.base).replay();o[1]['pts']=7
  with self.assertRaises(ValueError):query(o,source_sha256=o[1]['source_sha256'])
 def test_generated_basis_not_valid_for_real_asset_or_fake_timeline(self):
  man=self.fixture();man['asset']['kind']='user_provided_video'
  with self.assertRaises(ValueError):Replay(man,self.base)
  man=self.fixture();man['game_id']='invented'
  with self.assertRaises(ValueError):Replay(man,self.base)
if __name__=='__main__':unittest.main()
