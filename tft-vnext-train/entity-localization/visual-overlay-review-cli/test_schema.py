import io,json,unittest
from pathlib import Path
from PIL import Image
from jsonschema import Draft202012Validator
from review import run
class Test(unittest.TestCase):
    def test_all_routes(self):
        s=json.loads(Path(__file__).with_name('review.schema.json').read_text());Draft202012Validator.check_schema(s);v=Draft202012Validator(s);a=io.BytesIO();Image.new('RGB',(640,360),'gray').save(a,format='PNG')
        for k in ['unknown','augment_choice','item_tooltip','trait_tooltip','generic_overlay','armory','damage_panel']:v.validate(run(a.getvalue(),k))
    def test_invalid_fact(self):
        s=json.loads(Path(__file__).with_name('review.schema.json').read_text());v=Draft202012Validator(s);a=io.BytesIO();Image.new('RGB',(640,360),'gray').save(a,format='PNG');q=run(a.getvalue());q['state_write']=True;self.assertTrue(list(v.iter_errors(q)))
if __name__=='__main__':unittest.main()
