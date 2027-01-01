import unittest
from evaluate import audit

class AuditIdentifierTests(unittest.TestCase):
    def test_optional_identifiers_cannot_silently_disable_checks(self):
        for k in ('source_family','content_cluster'):
            for v in ('', ' ', 'leading ', 0, False, []):
                with self.subTest(k=k,v=v), self.assertRaisesRegex(ValueError, 'invalid split audit identifier'):
                    audit([{'group':'match','split':'test',k:v}])
    def test_whitespace_is_not_a_distinct_match(self):
        with self.assertRaisesRegex(ValueError, 'invalid split audit identifier'):
            audit([{'group':'match','split':'train'},{'group':'match ','split':'test'}])
    def test_null_optional_ids_unchanged_and_explicit_leakage_refused(self):
        self.assertEqual(audit([{'group':'match','split':'test','source_family':None}]), {'group':1})
        with self.assertRaisesRegex(ValueError, 'split leakage'):
            audit([{'group':'a','split':'train','source_family':'shared'},
                   {'group':'b','split':'test','source_family':'shared'}])
