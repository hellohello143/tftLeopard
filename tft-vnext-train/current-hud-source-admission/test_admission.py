import io,json,unittest
from PIL import Image
from admission import admit,sha,SCHEMA
def dump(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def fixture(mode='standard',geometry='complete_reviewed_delivered'):
 im=Image.new('RGB',(16,12));im.putdata([(x*9,y*13,(x+y)*7) for y in range(12) for x in range(16)])
 out=io.BytesIO();im.save(out,'PNG');src=out.getvalue();h=sha(src)
 status='unknown' if mode=='unknown' else 'source_asserted'
 doc=dict(schema='current_hud_declared_source_context/1',source_sha256=h,platform='global_pc',set_id=19,mode=mode,status=status,evidence_kind='none' if mode=='unknown' else 'explicit_source_statement',source_text_sha256=None if mode=='unknown' else sha(('generated source declaration '+mode).encode()))
 ctx=dump(doc)
 c=dict(sha256=sha(ctx),source_sha256=h,declaration_kind='explicit_source_context',platform='global_pc',set_id=19,mode=mode,status=status,reviewer='source-reviewer')
 anchors=[]
 for role,b in zip(('stage_anchor','level_anchor','gold_anchor','own_board_anchor'),([0,0,4,4],[4,0,8,4],[8,0,12,4],[0,4,8,12])):
  anchors.append(dict(role=role,source_sha256=h,roi_xyxy=b,roi_rgb_sha256=sha(im.crop(b).tobytes())))
 r=dict(schema=SCHEMA,source_sha256=h,source_rgb_sha256=sha(im.tobytes()),delivered_size=list(im.size),source_context=c,reviewer='anchor-reviewer',anchors=anchors,review_before_model=True,geometry=geometry,viewport=[0,0,16,12],mode_conflict=False)
 return src,ctx,r
def run(src,ctx,r):
 b=dump(r);return admit(src,ctx,b,sha(b))
class SourceAdmission(unittest.TestCase):
 def test_candidate_only(self):
  z=run(*fixture());self.assertTrue(z['current_standard_private_candidate_route_allowed'])
  for k in ('qualification','native_capture_verified','training','redistribution','source_authentication_verified'):self.assertIs(z[k],False)
  self.assertIs(z['candidate_only'],True)
 def test_excluded_modes(self):
  for m in ('revival','unknown','other'):
   with self.subTest(mode=m):self.assertFalse(run(*fixture(m))['current_standard_private_candidate_route_allowed'])
 def test_geometry(self):
  for g in ('partial','resampled','unknown'):
   with self.subTest(geometry=g):self.assertFalse(run(*fixture(geometry=g))['current_standard_private_candidate_route_allowed'])
 def test_mode_conflict_and_missing_anchor(self):
  s,c,r=fixture();r['mode_conflict']=True;self.assertFalse(run(s,c,r)['current_standard_private_candidate_route_allowed'])
  s,c,r=fixture();r['anchors'].pop();self.assertFalse(run(s,c,r)['current_standard_private_candidate_route_allowed'])
  s,c,r=fixture();r['reviewer']=r['source_context']['reviewer'];self.assertFalse(run(s,c,r)['current_standard_private_candidate_route_allowed'])
 def test_tamper(self):
  edits=(lambda r:r.update(source_sha256='0'*64),lambda r:r.update(source_rgb_sha256='0'*64),lambda r:r['source_context'].update(mode='revival'),lambda r:r['anchors'][0].update(roi_rgb_sha256='0'*64),lambda r:r['anchors'][0].update(source_sha256='0'*64),lambda r:r['anchors'][0].update(roi_xyxy=[0,0,17,2]),lambda r:r['anchors'].append(r['anchors'][0]),lambda r:r.update(review_before_model=False),lambda r:r.update(qualification=True),lambda r:r.pop('schema'))
  for i,edit in enumerate(edits):
   with self.subTest(edit=i):
    s,c,r=fixture();edit(r)
    with self.assertRaises(ValueError):run(s,c,r)
 def test_receipt_pin(self):
  s,c,r=fixture();b=dump(r)
  with self.assertRaises(ValueError):admit(s,c,b,'0'*64)
  with self.assertRaises(ValueError):run(s,c+b' ',r)
 def test_old_manifest_is_not_v1_receipt(self):
  s,c,_=fixture()
  with self.assertRaises(ValueError):run(s,c,{'game':{'set':19}})
