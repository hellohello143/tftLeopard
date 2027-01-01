"""Opt-in, isolated snapshot of validated, causally eligible historical inputs."""
from bisect import bisect_right
from collections import defaultdict, deque
from copy import deepcopy
from ontology import validate, FIELDS

class HistorySnapshot:
    """Validate and copy one bundle; repeat bounded history queries without revalidation.

    The field catalog and input bundle are captured at construction. Rebuild
    after changes. Never reconstructs current state or grants new eligibility.
    """
    def __init__(self, rows):
        rows=deepcopy(list(rows))
        problems=validate(rows)
        if problems:raise ValueError('; '.join(problems))
        byid={r['id']:r for r in rows}
        eligible={r['id'] for r in rows
                  if r['method'] not in {'api','unavailable'}
                  and FIELDS[r['field']]['role']=='input'
                  and r['status'] not in {'unknown','out_of_scope','conflict'}}
        descendants=defaultdict(list)
        q=deque()
        for i in eligible:
            row=byid[i]
            for d in row.get('depends_on',[]):
                descendants[d].append(i)
                parent=byid[d]
                if (d not in eligible or (parent['segment'],parent['pov']) !=
                    (row['segment'],row['pov'])):
                    q.append(i)
        while q:
            bad=q.popleft()
            if bad in eligible:
                eligible.remove(bad);q.extend(descendants[bad])
        groups=defaultdict(list)
        for r in sorted(rows,key=lambda x:(x['available_ms'],x['at_ms'],x['id'])):
            if r['id'] not in eligible:continue
            key=(r['segment'],r['pov'])
            groups[(*key,True)].append(r)
            if not r['synthetic']:groups[(*key,False)].append(r)
        self._groups={k:([r['available_ms'] for r in rs],rs) for k,rs in groups.items()}

    def history(self,segment,pov,cutoff,include_synthetic=False):
        if not isinstance(segment,str) or not isinstance(pov,str) or type(cutoff) is not int:
            raise ValueError("expected string segment/POV and integer cutoff")
        times,rows=self._groups.get((segment,pov,bool(include_synthetic)),([],[]))
        return deepcopy(rows[:bisect_right(times,cutoff)])
