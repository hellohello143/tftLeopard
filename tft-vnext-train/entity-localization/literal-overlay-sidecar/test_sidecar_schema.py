import io,hashlib,json,unittest
from pathlib import Path
from PIL import Image
from jsonschema import Draft202012Validator
from literal import run
class Test(unittest.TestCase):
    def test_schema_valid_unknown(self):
        s=json.loads(Path(__file__).with_name('sidecar.schema.json').read_text());Draft202012Validator.check_schema(s);v=Draft202012Validator(s)
        b=io.BytesIO();Image.new('RGB',(80,40),'pink').save(b,format='PNG');raw=b.getvalue();h=hashlib.sha256(raw).hexdigest();review=dict(source_sha256=h,frame_size=[80,40],coordinates='source_pixel_xyxy_half_open',state_write=False,canonical_state=None,groups={'card_candidates':[dict(candidate_key=h+':card_candidates:0',name_strip_candidate=[2,2,40,20])]})
        a=run(raw,review)[0];v.validate(a);a['value']='promoted';self.assertTrue(list(v.iter_errors(a)))
if __name__=='__main__':unittest.main()
