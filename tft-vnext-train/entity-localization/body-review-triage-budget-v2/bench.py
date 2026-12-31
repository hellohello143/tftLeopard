"""Compare allocation under equal fictional person-minute budgets. No time saved measured."""
import json,tempfile
from pathlib import Path
from fixtures import create
from budget_triage import plan
def go():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);doc,hints=create(root);budgets=dict(train=80,calibration=50,locked_test=50)
        q=plan(doc,hints,root,budgets,20261231,True)
        return dict(scope='48 original generated noise fixtures and fictional caller cost/observation estimates. Compare equal person-minute budget on the same source candidates, seed and group-balance policy. No human reviews, no labels, no measured annotation cost or savings, no media admitted to training.',seed=q['seed'],budgets=budgets,generated_fixture_count=len(doc['sources']),stratified=q['private_steward_summary'],group_random_control=q['private_control_summary'],training_admitted=0)
if __name__=='__main__':print(json.dumps(go(),indent=2))
