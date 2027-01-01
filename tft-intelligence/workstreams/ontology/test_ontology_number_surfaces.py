"""Generated numeric failure controls for ontology agent entry points."""
import copy
import unittest
from ontology import HERE, load, validate, value_ok

class NumberSurfaces(unittest.TestCase):
    def test_numeric_observation_and_confidence(self):
        self.assertTrue(value_ok('num',10**30))
        self.assertFalse(value_ok('num',True))
        self.assertFalse(value_ok('num',float('inf')))
        rows=load(HERE/'fixtures.jsonl')
        row=copy.deepcopy(rows[0])
        row.update(field='economy.secondary_resource_value',value=10**400)
        self.assertEqual(validate([row]),['1: expected num'])
        row.update(value=20,confidence=10**400,calibration_id='synthetic')
        self.assertEqual(validate([row]),['1: confidence requires [0,1] and calibration ID'])

    def test_exact_integer_dependency_time(self):
        rows=load(HERE/'fixtures.jsonl')
        rows[0]['available_ms']=10**400
        self.assertIn('gd: parent available later',validate(rows))
