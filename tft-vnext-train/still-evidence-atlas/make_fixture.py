"""Original generated screenshot evidence fixture (no source pixels)."""
import hashlib,json
from pathlib import Path
from still_builder import Builder
from still_contract import canon
def sha(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def make():
    b=Builder(False,"Generated still evidence demonstration, not gameplay")
    patch=b.patch("fixture","fixture-reference-1")
    cat,roster=b.catalog(patch,sha(["toy catalog","faux-unit-a","faux-unit-b","faux-item-a"]),"fixture-reference-1","fixture:catalog",[
        {"kind":"unit","canonical_key":"faux-unit-a","display_name":"Toy Unit A"},{"kind":"unit","canonical_key":"faux-unit-b","display_name":"Toy Unit B"},{"kind":"item","canonical_key":"faux-item-a","display_name":"Toy Item A"}])
    s=b.still(sha=sha("generated still A"),locator="fixture:still-A",group_key="fixture-source-family-1",width=640,height=400,viewport=[0,20,640,380],
              view_role="own",view_status="verified_visible_context",view_box=[0,20,640,380],note="Toy geometric still; simulated own context only, no game.")
    s2=b.still(sha=sha("generated still B"),locator="fixture:still-B",group_key="fixture-source-family-1",width=640,height=400,
               view_role="unknown",note="Same synthetic source family; does not establish a match.")
    reviewer="generated-reviewer-a";run=b.run("fixture-prototype","version-1",sha("synthetic detector config"))
    def ev(s,label,box):return b.evidence(s,"visible_pixels","fixture:"+label,"Generated geometric signal; not real RGB crop.",box,sha([s,label,box]),"generated_signal")
    hud=b.subject(s,"hud_field","gold");e=ev(s,"gold",[300,360,350,390])
    a=b.claim(s,hud,"economy.gold","manual_label","known","visible_text",value=42,reviewer=reviewer,evidence=[e],note="Generated visible number.")
    p=b.claim(s,hud,"economy.gold","machine_prediction","ambiguous","machine_only",run=run,evidence=[e],candidates=[{"value":41,"raw_score":.91,"score_kind":"raw_score"},{"value":42,"raw_score":.85,"score_kind":"raw_score"}])
    b.relation(p,a,"conflicts","Candidate top differs from manual figure; preserve both.")
    stage=b.subject(s,"hud_field","stage");e2=ev(s,"stage",[270,25,340,50]);b.claim(s,stage,"phase.round_raw","manual_label","known","visible_text",value="2-1",reviewer=reviewer,evidence=[e2],note="Toy visible stage string.")
    level=b.subject(s2,"hud_field","level");e3=ev(s2,"level",[30,360,90,390]);b.claim(s2,level,"lobby.level","manual_label","not_visible","unknown",reviewer=reviewer,evidence=[e3],note="Slot covered; no value.")
    b.claim(s2,level,"lobby.level","machine_prediction","ambiguous","machine_only",run=run,evidence=[e3],candidates=[{"value":5,"score_kind":"rank_only"}],note="Designed hidden false-candidate test; never accepted.")
    board=b.subject(s,"board_region","board");bb=[80,80,560,310];be=ev(s,"board",bb)
    b.claim(s,board,"geometry.board","manual_label","known","reviewed_geometry",value=bb,reviewer=reviewer,evidence=[be],note="Toy board region.")
    bench=b.subject(s,"bench_region","bench");qb=[70,310,570,350];qe=ev(s,"bench",qb);b.claim(s,bench,"geometry.bench","manual_label","known","reviewed_geometry",value=qb,reviewer=reviewer,evidence=[qe],note="Toy bench region.")
    body=b.subject(s,"unit_body","body-1",board);bu=[210,135,248,205];ue=ev(s,"unit",bu)
    b.claim(s,body,"geometry.body","manual_label","known","reviewed_geometry",value=bu,reviewer=reviewer,evidence=[ue],note="Toy unit body extent only.")
    b.claim(s,body,"unit.identity","manual_label","unknown","unknown",reviewer=reviewer,evidence=[ue],note="Body geometry cannot establish identity.")
    b.claim(s,body,"unit.identity","machine_prediction","ambiguous","machine_only",run=run,evidence=[ue],
            candidates=[{"value":"faux-unit-a","catalog_entry_id":roster["faux-unit-a"],"score_kind":"similarity","raw_score":.80},{"value":"faux-unit-b","catalog_entry_id":roster["faux-unit-b"],"score_kind":"similarity","raw_score":.75}])
    item=b.subject(s,"item_slot","item-1",body);ib=[213,180,224,191];ie=ev(s,"item",ib)
    b.claim(s,item,"geometry.item_slot","manual_label","known","reviewed_geometry",value=ib,reviewer=reviewer,evidence=[ie],note="Toy item icon area; holder not verified.")
    b.claim(s,item,"item.identity","machine_prediction","ambiguous","machine_only",run=run,evidence=[ie],candidates=[{"value":"faux-item-a","catalog_entry_id":roster["faux-item-a"],"score_kind":"rank_only"}])
    shop=b.subject(s,"shop_slot","shop-1");se=ev(s,"shop",[110,350,180,397]);b.claim(s,shop,"shop.identity","manual_label","known","visible_text",value="faux-unit-a",entry=roster["faux-unit-a"],reviewer=reviewer,evidence=[se],note="Toy explicitly visible shop name.")
    return b.finish()
if __name__=="__main__":
    p=Path(__file__).resolve().parent/"generated-fixture.json";p.write_text(json.dumps(make(),indent=2)+"\n")
