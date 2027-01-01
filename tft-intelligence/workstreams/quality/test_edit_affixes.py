from itertools import product
import unittest
from evaluate import edit

def reference(a,b):
    prev=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        row=[i]
        for j,d in enumerate(b,1):row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(c!=d)))
        prev=row
    return prev[-1]

class EditParity(unittest.TestCase):
    def test_exhaustive_short_unicode_cases(self):
        strings=[''.join(s) for n in range(5) for s in product('aé甲',repeat=n)]
        for a,b in product(strings,repeat=2):self.assertEqual(edit(a,b),reference(a,b))
    def test_long_shared_affixes(self):
        for a,b in [('a'*120+'X'+'é'*80,'a'*120+'Y'+'é'*80),('abxx','abyyxx'),('abc','abc'),('xxx','yyy'),('a','ab')]:
            self.assertEqual(edit(a,b),reference(a,b))
