import io,json,unittest
from PIL import Image,ImageDraw
from review import run
def src(im):b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
class Test(unittest.TestCase):
    def test_unknown(self):
        r=run(src(Image.new('RGB',(640,360),'grey')));self.assertEqual(r['groups'],{});self.assertIsNone(r['canonical_state']);self.assertFalse(r['scene_verified'])
    def test_blank_explicit(self):
        b=src(Image.new('RGB',(640,360),'black'))
        for scene in ['augment_choice','armory','damage_panel','trait_tooltip']:
            r=run(b,scene);self.assertFalse(r['state_write']);self.assertTrue(all(v==[] for v in r['groups'].values()));self.assertEqual(len(r['source_sha256']),64);json.dumps(r,allow_nan=False)
    def test_card(self):
        im=Image.new('RGB',(640,360),(57,77,48));d=ImageDraw.Draw(im)
        for l in (115,259,403):
            d.rectangle((l,93,l+116,271),fill=(93,78,190));d.rectangle((l+19,110,l+97,254),fill=(10,9,22));d.rectangle((l+40,128,l+72,152),fill=(253,197,85))
        r=run(src(im),'augment_choice');a=r['groups']['card_candidates'];self.assertEqual(len(a),3);self.assertEqual(len(set(q['candidate_key'] for q in a)),3);self.assertTrue(all(q['canonical_augment_id'] is None and q['status']=='unreviewed_candidate' for q in a))
if __name__=='__main__':unittest.main()
