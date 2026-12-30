#!/usr/bin/env python3
"""Offline immutable item lifecycle observation contract and query functions."""
import json, re
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
# code : (semantic meaning, minimum evidence instruction, source of ambiguity)
EVENTS={
 'inventory_visible':('Visible inventory snapshot','At least one visible slot or explicit empty-state evidence.','Hidden inventory is not empty.'),
 'item_seen':('An item definition is recognized on screen','Timestamped icon/tooltip with view ownership.','Similar icons or icons changing across patches.'),
 'item_unidentified':('Item present with unresolved definition','Bounding region and screenshot locator or annotation reference.','Multiple plausible definitions are allowed.'),
 'item_lost_visibility':('View no longer supports tracking an object','Scene cut, hover closing, board switch, or occlusion.','Never equate with destruction.'),
 'item_offered':('One candidate in a selectable offer','Source-specific choice UI and offer-group link.','Never equals received.'),
 'offer_rerolled':('A choice set changed after a reroll','Observable old/new offers plus reroll interaction, otherwise infer.','Refresh/cut may resemble reroll.'),
 'item_selected':('Choice made from offer','Selected state or unambiguous input/outcome.','Choice timeout may select automatically; maker unknown.'),
 'item_granted':('Item enters owner possession','Before/after or explicit grant + destination.','Exact loot origin may be unknown.'),
 'loot_revealed':('Loot opens revealing visible item(s)','Reveal or related event reference.','Off-camera pieces or overflow may be missing.'),
 'carousel_acquired':('A carousel unit or loose item was taken','Carousel choice with agent-visible recipient/ref.','Not necessarily manually equipped.'),
 'item_equipped':('Inventory item attached to holder','Visible pre/post or continuous attach interaction.','Newly revealed holder is not proof of equip time.'),
 'item_moved':('Instance changes location','Continuity, same tracked instance, source and destination.','Same-name duplicate instances cannot be swapped by assumption.'),
 'item_removed':('Item detached from its holder','Track holder/pre-state and post-state.','Do not infer remover consumed.'),
 'holder_sold':('Holder is sold; equipped items may return','Visible sale action or labeled causal inference.','Board disappearance alone is not a sale.'),
 'item_returned':('Item returned to inventory','Trace holder or ground to visible inventory.','Return and acquisition are distinct.'),
 'item_combined':('Components consumed into a resulting item','Unique result and visible inputs or clearly labeled inference.','Duplicate ingredients are a multiset; recipe presence alone never proves a craft.'),
 'item_reforged':('Reforger or comparable mechanic transformed an item','Transformation evidence with input and output; tool instance optional.','Do not assume reroll merely because identity changed.'),
 'item_upgraded':('An item upgrades or becomes radiant or another tier','Mechanic + pre/post identity when visible.','Common name does not license inferred radiant identity.'),
 'item_downgraded':('An item transitions to lower tier','Verified mechanic and observable transition.','Never infer from status icon alone.'),
 'item_split':('One item yields multiple components or outputs','One input to multiple new identities with causal proof.','Outcome can be partially visible.'),
 'item_transformed':('Unspecified rule changes the identity','Pre/post or explicit change with unknown cause allowed.','Possible interruption or unrelated item.'),
 'consumable_used':('Consumable applied to target or board','Consumption animation/action or manual trace.','Inventory count change alone is insufficient.'),
 'charges_changed':('Instance charges or remaining uses changed','Readable values or explicit gauge and uncertainty.','Missing display is unknown, not zero.'),
 'stack_count_changed':('Effect stacks changed','Legible counter or unique visual evidence.','Derived damage is not observed stacks.'),
 'temporary_created':('Temporary item instance produced','Rule provenance and visible new item; unknown provenance permitted.','Distinguish permanence, generation root, and holder.'),
 'temporary_expired':('Temporary instance ceases to exist','Rule plus before/after proof; use lost_visibility if merely hidden.','Effect end is distinct from permanent removal.'),
 'item_proc':('Mechanically attributable item effect triggers','Unique visual/tooltip/combat telemetry; rule alone is not a proc.','Shared visuals and simultaneous damage easily confounded.'),
 'item_effect_ended':('Active effect ends','Observable effect expiry or explicit rule-derived hypothesis.','No visual evidence is not zero uptime.'),
 'item_disposed':('Confirmed item disappears irreversibly','Supported disposal or destruction event.','Hidden, traded and sold are different.'),
 'item_sent':('Item transferred to partner or other participant','Mode allows sending and source is visible.','Unseen recipient receipt remains unknown.'),
 'item_received':('Partner transfer received','Destination receipt visible or postgame/authorized source confirms.','Do not auto-pair with sender event.'),
 'item_in_terminal_board':('Server postgame or final-screen holder equipment','Source explicitly postgame, or terminal snapshot.','Not evidence of acquisition, direction, exact timing or earlier position.')
}
ORIGINS=['visible','official_postgame','inferred','unknown']
CATEGORIES=['component','completed','emblem','radiant','artifact','support','consumable','armory_or_choice','temporary_or_generated','tactician_equipment','set_mechanic','mode_specific','internal_or_placeholder','unknown']
SLOTS=['inventory','board_unit','bench_unit','carousel_unit','armory','loot','ground','partner','combat_effect','unknown']
def load_rows(fn):
    return [json.loads(s) for s in (P/fn).read_text().splitlines() if s]
def check(e):
    errors=[]
    for k in ('event_id','dataset_tier','game_id','pov_id','event_type','time_ms','available_ms','source_kind','evidence','inputs','outputs','confidence','attribution','location_before','location_after'):
        if k not in e:errors.append('missing '+k)
    if errors:return errors
    t=e['time_ms'];a=e['available_ms'];n=e['evidence'];kind=e['source_kind']
    if e['event_type'] not in EVENTS:errors.append('event_type')
    if kind not in ORIGINS:errors.append('source_kind')
    if e['dataset_tier'] not in ('synthetic','annotated','candidate'):errors.append('dataset_tier')
    if not isinstance(t,list) or len(t)!=2 or not all(type(x) is int and x>=0 for x in t) or t[1]<t[0]:errors.append('time_bounds')
    elif type(a) is not int or a<t[1]:errors.append('evidence_available_after_interval')
    if kind!='unknown' and (not isinstance(n,list) or not n):errors.append('missing_evidence')
    if not isinstance(n,list) or not all(isinstance(z,dict) and isinstance(z.get('ref'),str) and z['ref'].strip() and z.get('medium') in ('video','frame','api','annotation','fixture') for z in n):errors.append('evidence_locator')
    if e['attribution'] not in ('direct','linked','hypothesis','unresolved'):errors.append('attribution')
    if kind=='inferred' and e['attribution'] not in ('hypothesis','unresolved'):errors.append('inference_not_observation')
    if kind=='official_postgame' and e['event_type']!='item_in_terminal_board':errors.append('postgame_not_timeline')
    if e['location_before'] not in SLOTS or e['location_after'] not in SLOTS:errors.append('location')
    if type(e['confidence']) not in (int,float) or not 0<=e['confidence']<=1:errors.append('confidence')
    for k in ['inputs','outputs']:
        if not isinstance(e[k],list) or not all(isinstance(z,dict) and isinstance(z.get('instance_id'),str) and bool(z['instance_id']) and 'ref' in z and (z['ref'] is None or isinstance(z['ref'],str)) for z in e[k]):
            errors.append(k+'_instances');continue
        ids=[z['instance_id'] for z in e[k]]
        if len(ids)!=len(set(ids)):errors.append(k+'_instance_ids_must_be_distinct')
    return errors
def as_of(events,game,pov,ms):
    """POV-safe predecision view; only evidence available then, no outcomes or hindsight."""
    safe=[]
    for x in events:
        if check(x) or x['game_id']!=game or x['pov_id']!=pov or x['source_kind']!='visible' or x['attribution'] not in ('direct','linked') or x['available_ms']>ms or x['time_ms'][1]>ms:continue
        # Never hand arbitrary enriched columns (placement, future_return, etc.) to a policy.
        y={k:x[k] for k in ('game_id','event_id','dataset_tier','pov_id','event_type','time_ms','available_ms','source_kind','attribution','confidence','location_before','location_after')}
        for k in ('inputs','outputs'):y[k]=[{field:q[field] for field in ('instance_id','ref')} for q in x[k]]
        y['evidence']=[{field:q[field] for field in ('medium','ref')} for q in x['evidence']]
        safe.append(y)
    return sorted(safe,key=lambda y:(y['available_ms'],y['time_ms'][1],y['event_id']))
def reverse_recipes(refs,mutator):
    return [r for r in load_rows('item_recipes.jsonl') if Counter(r['input_refs'])==Counter(refs) and mutator in r['compatible_listing_mutators']]
def find_items(q,source):
    """Identifier/name search only within one declared provider snapshot."""
    q=q.casefold()
    return [r for fn in ('riot_items.jsonl','community_item_definitions.jsonl') for r in load_rows(fn) if r['source_id']==source and q in (r.get('provider_item_id','').casefold(),(r.get('display_name') or '').casefold())]
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__);sp=ap.add_subparsers(dest='action',required=True)
    f=sp.add_parser('find');f.add_argument('source');f.add_argument('query')
    f=sp.add_parser('recipe');f.add_argument('mutator');f.add_argument('component_refs',nargs='+')
    f=sp.add_parser('check');f.add_argument('filename',type=Path)
    f=sp.add_parser('as-of');f.add_argument('filename',type=Path);f.add_argument('game');f.add_argument('pov');f.add_argument('ms',type=int)
    a=ap.parse_args()
    if a.action=='find': out=find_items(a.query,a.source)
    elif a.action=='recipe':out=reverse_recipes(a.component_refs,a.mutator)
    else:
        ev=[json.loads(s) for s in a.filename.read_text().splitlines() if s]
        if a.action=='check':
            bad=[(n,check(e)) for n,e in enumerate(ev,1) if check(e)];print(json.dumps(dict(total=len(ev),invalid=bad)));raise SystemExit(int(bool(bad)))
        out=as_of(ev,a.game,a.pov,a.ms)
    for r in out: print(json.dumps(r,ensure_ascii=False))
