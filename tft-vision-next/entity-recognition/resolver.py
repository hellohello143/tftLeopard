"""Conservative gate for a host application's reviewed ID ledger. Does not inspect pixels.
Only authenticating the ledger, rights records and observation upstream makes a join trustworthy.
Rights to train or release are separate from ability to resolve a reference for research.
"""
SCOPE=('game_patch','catalog_version','set_id','queue','engine','namespace','entity_kind')
def resolve(obs, ledger):
    # Anchor retrieval to the actual provider ID, never the display name or RF100 label.
    if any(not isinstance(obs.get(k),str) or not obs[k].strip() for k in (*SCOPE,'provider_key','surface','evidence_id')):
        return None,'missing_scope_or_anchor'
    if obs.get('match_type') not in ('adjudicated_visual','explicit_provider_id'):
        return None,'insufficient_evidence'
    if obs.get('visible') is not True: return None,'not_visible'
    hits=[r for r in ledger if r.get('review_status')=='approved' and all(r.get(k)==obs.get(k) for k in (*SCOPE,'provider_key')) and obs['surface'] in r.get('approved_surfaces',[]) and r.get('evidence_refs') and r.get('reviewer_id') and r.get('canonical_id')]
    if len(hits)!=1: return None,'no_unique_approved_mapping'
    return hits[0]['canonical_id'],'approved_scoped_mapping'
