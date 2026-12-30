"""Generated-only controls. No private screenshot, label, profile or checkpoint used."""
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image,ImageDraw
import coin_anchor_predictor as anchor
import coin_guarded_predictor as guard
from geometry import panel_candidates
from roi_panel_guarded_predictor import panel_candidates_roi

def fake_image(coin=True,digits=True,clipped=False):
    im=Image.new('RGB',(1280,720),(25,28,29))
    d=ImageDraw.Draw(im)
    if coin:
        d.ellipse([645,592,657,601],fill=(187,155,66))
        d.ellipse([648,596,652,598],fill=(25,28,29))
    if digits:d.rectangle([664,586 if clipped else 592,667,602],fill=(220,224,224))
    return im
PANEL={'panel_origin_xy':[220,588]}
class GeneratedHudTests(unittest.TestCase):
    def test_coin_plus_adjacent_whole_number(self):
        pairs=anchor.coin_token_pairs(fake_image(),PANEL);self.assertEqual(len(pairs),1)
        self.assertLessEqual(pairs[0]['roi'][0],664);self.assertGreaterEqual(pairs[0]['roi'][2],668)
    def test_number_without_currency_marker(self):
        self.assertEqual(anchor.coin_token_pairs(fake_image(coin=False),PANEL),[])
    def test_coin_without_number(self):
        self.assertEqual(anchor.coin_token_pairs(fake_image(digits=False),PANEL),[])
    def test_glyph_cut_by_search_boundary(self):
        self.assertEqual(anchor.coin_token_pairs(fake_image(clipped=True),PANEL),[])
    def test_mandatory_anchor_blocks_preexisting_wrong_fast_value(self):
        z={'status':'research_candidate_only','panel_eligible':True,'panel_geometry_evidence':PANEL,'fields':{'economy.gold':{'value':6,'roi':[10,10,20,20],'attempts':[]}}}
        with patch.object(guard.fast,'predict',return_value=z):
            self.assertIsNone(guard.predict(fake_image(coin=False))['fields']['economy.gold']['value'])
    def test_disagreeing_spatial_readers_abstain(self):
        z={'status':'research_candidate_only','panel_eligible':True,'panel_geometry_evidence':PANEL,'fields':{'economy.gold':{'value':None,'roi':None,'attempts':[]}}}
        with patch.object(guard.fast,'predict',return_value=z),patch.object(guard.shared,'pp_fast',side_effect=[{'value':3},{'value':39}]):
            self.assertIsNone(guard.predict(fake_image())['fields']['economy.gold']['value'])
    def test_unguarded_short_guess_cannot_override_genuine_longer_token(self):
        z={'status':'research_candidate_only','panel_eligible':True,'panel_geometry_evidence':PANEL,'fields':{'economy.gold':{'value':36,'roi':None,'attempts':[]}}}
        with patch.object(guard.fast,'predict',return_value=z),patch.object(guard.shared,'pp_fast',side_effect=[{'value':1036},{'value':1036}]):
            self.assertIsNone(guard.predict(fake_image())['fields']['economy.gold']['value'])
    def test_all_four_candidates_exact_on_generated_images(self):
        for seed in range(3):
            im=Image.fromarray(np.random.default_rng(seed).integers(0,256,(720,1280,3),dtype=np.uint8))
            self.assertEqual(panel_candidates(im),panel_candidates_roi(im))
if __name__=='__main__':unittest.main()
