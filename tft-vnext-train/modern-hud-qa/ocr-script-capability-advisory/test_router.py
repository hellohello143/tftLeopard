import unittest
from router import assess,MODELS
B={'source_sha256':'a'*64,'roi_sha256':'b'*64,'review_receipt_sha256':'c'*64}
# Generated dictionaries only for pure policy tests, not actual model claims.
BASE=['','A','B','C','e','é',' ','1','2','3','4','5','6','7','8','9','0','-']
M={k:BASE for k in MODELS}
def ev(s,field='shop_name',visibility='visible_literal'):
    return dict(B,schema='independently_reviewed_visible_text_v1',field=field,visibility=visibility,text=s)
class Test(unittest.TestCase):
    def test_korean_thai_mixed_no_supported_route(self):
        for literal in ('한글','ภาษาไทย','A한','กิ่'):
            z=assess(ev(literal),B,M)
            self.assertEqual(z['visible_text'],literal)
            self.assertEqual(z['status'],'unsupported_visible_literal_by_local_inventory')
            self.assertIsNone(z['selected_model']);self.assertIsNone(z['accepted_identity_or_game_state'])
    def test_actual_text_not_normalized(self):
        literal='e\u0301'
        z=assess(ev(literal),B,M);self.assertEqual(z['visible_text'],literal)
        self.assertEqual(z['status'],'unsupported_visible_literal_by_local_inventory')
        self.assertEqual(assess(ev('é'),B,M)['status'],'default_dictionary_can_represent')
    def test_latin_numeric_ambiguous(self):
        for e in [ev('A B'),ev('3-4','stage','visible_canonical_numeric'),ev('4','gold','visible_canonical_numeric')]:
            z=assess(e,B,M);self.assertEqual(z['status'],'default_dictionary_can_represent')
            self.assertIsNone(z['language_from_script_or_numeric'])
            self.assertTrue(z['default_policy_unchanged']);self.assertIsNone(z['selected_model'])
    def test_locale_hint_not_reference(self):
        e=ev('A');e['locale']='ko_KR'
        self.assertEqual(assess(e,B,M)['status'],'invalid_or_unbound_evidence')
    def test_bound_receipts(self):
        e=ev('A');e['roi_sha256']='d'*64
        self.assertEqual(assess(e,B,M)['status'],'invalid_or_unbound_evidence')
        self.assertEqual(assess(ev('A'),dict(B,review_receipt_sha256='f'*64),M)['status'],'invalid_or_unbound_evidence')
    def test_hidden_occluded_no_value(self):
        for status in ['hidden','occluded_partial','unreadable','unknown']:
            self.assertEqual(assess(ev(None,visibility=status),B,M)['status'],'unavailable_visible_evidence')
            self.assertEqual(assess(ev('A',visibility=status),B,M)['status'],'invalid_or_unbound_evidence')
    def test_not_automatic_model_switch(self):
        models=dict(M,ppocrv6_medium=BASE+['한'])
        r=assess(ev('한'),B,models)
        self.assertEqual(r['status'],'alternative_dictionary_can_represent_not_validated')
        self.assertIsNone(r['selected_model']);self.assertIsNone(r['accepted_identity_or_game_state'])
    def test_canonical_numeric_never_full_locale_label(self):
        self.assertEqual(assess(ev('Lv. 4','level','visible_canonical_numeric'),B,M)['status'],'invalid_or_unbound_evidence')
        self.assertEqual(assess(ev('๔','level','visible_canonical_numeric'),B,M)['status'],'invalid_or_unbound_evidence')
        self.assertEqual(assess(ev('4','level_label','visible_canonical_numeric'),B,M)['status'],'invalid_or_unbound_evidence')
