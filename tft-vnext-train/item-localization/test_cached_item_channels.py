"""Generated source-safe parity checks for optional cached item-slot features."""
import json
import unittest
import numpy as np
from item_localize import features, predict_many
from item_synthetic import draw_scene

class _FixedClassifier:
    def predict_proba(self, mat):
        # Feature-dependent deterministic test stub; no trained recognition.
        p = np.clip(mat[:,3],0,1)*.5
        return np.stack([p,.75-p,np.full_like(p,.25)],axis=1)

class _FixedRegressor:
    def predict(self, mat):
        z=mat[:,3]*.01
        return np.stack([z,-z,-z,z],axis=1)

class CachedItemChannelsTests(unittest.TestCase):
    def test_source_safe_feature_and_candidate_parity(self):
        model={"classifier":_FixedClassifier(),"regressor":_FixedRegressor()}
        canon=lambda a:json.dumps(a,sort_keys=True,separators=(",",":"),allow_nan=False)
        for i in range(6):
            rgb,hints=draw_scene(1454000+i,("train","challenge")[i%2])
            hints += [dict(hint_id="invalid",hint_xyxy=[0,0,1,1]),
                      dict(hint_id="edge",hint_xyxy=[-5,-4,17,12]),
                      dict(hint_id="out",hint_xyxy=[-25,-25,-4,-4])]
            for hint in hints:
                old=features(rgb,hint);new=features(rgb,hint,cache_channels=True)
                if old is None:self.assertIsNone(new)
                else:self.assertEqual(old.tobytes(),new.tobytes())
            for baseline in (False,True):
                self.assertEqual(canon(predict_many(rgb,hints,model,.5,baseline)),
                                 canon(predict_many(rgb,hints,model,.5,baseline,cache_channels=True)))

if __name__=="__main__":unittest.main()
