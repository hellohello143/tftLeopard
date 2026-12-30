"""Author a tiny *synthetic* reproducible replay fixture. No real match or Riot assets."""
from pathlib import Path
import hashlib,json
from contract import VERSION,TABLES
HERE=Path(__file__).resolve().parent
def dump(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def make():
    ex=HERE/"example";ex.mkdir(exist_ok=True)
    demo={"notice":"Synthetic timeline; not footage, API content, or genuine player data.","frames":[{"t":100,"p":"A","gold_raw":"1O","gold_human":10,"items":["demo:sword"],"bench_unit":"demo:unit_a"},{"t":150,"p":"A","shop":"covered by mock overlay"},{"t":200,"p":"A","events":["equipped demo:sword on demo:unit_a"]},{"t":300,"p":"B","gold_human":42}]}
    dump(ex/"mock-pov.json",demo);dump(ex/"mock-api.json",{"notice":"Fabricated end-of-game API-like fixture; not a Riot API response.","placement":2,"held_item":"demo:sword"})
    d={"schema_version":VERSION,"release_id":"tft-synthetic-v1","description":"Synthetic interoperability example, not footage or evaluation evidence.",**{t:[] for t in TABLES}}
    def add(t,*v):
        assert len(v)==len(TABLES[t]),(t,v)
        d[t].append(dict(zip(TABLES[t],v)))
    add("patches","demo","synthetic-set","fixture.1","fixture","en_US")
    for id,path,kind in [("src-frames","mock-pov.json","fixture"),("src-final","mock-api.json","api")]:
        add("sources",id,kind,path,hashfile(ex/path),"own","Original fictional fixture authored for local testing.","synthetic")
    add("runs","run-v1","human-authored-fixture","1",hashlib.sha256(b"synthetic-only/v1").hexdigest())
    add("split_groups","group-A","unsplit","Synthetic fixtures are excluded from model evaluation.")
    add("games","game-A","demo","demo:game-A","group-A","synthetic","Integer milliseconds from first fictional gameplay frame.")
    for i,k in enumerate("AB"):add("participants",f"p{k}","game-A",i,"player")
    add("rounds","r1","game-A",2,1,0,1000)
    for k,ty,cat,owner in [("player-a","player",None,"pA"),("player-b","player",None,"pB"),("unit-a","unit","demo:unit_a","pA"),("item-a","item","demo:sword","pA"),("shop-a","shop_slot",None,"pA")]:add("entities",k,"game-A",ty,cat,owner)
    for k,start,end,p in [("sa",0,250,"pA"),("sb",250,500,"pB")]:add("segments",k,"game-A","src-frames",p,start,end,start,end,"confirmed","player")
    for k,seg,tm,idx in [("frame-100","sa",100,0),("frame-150","sa",150,1),("frame-200","sa",200,2),("frame-300","sb",300,3)]:add("evidence",k,"game-A","src-frames",seg,tm,tm,None,"/frames/"+str(idx))
    add("evidence","api-final","game-A","src-final",None,None,None,None,"/placement")
    def fact(id,subject,field,pov,lo,hi,av,mode,status,val,conf,access,note,e):
        add("facts",id,"game-A","r1",subject,field,pov,lo,hi,av,mode,status,val,conf,"run-v1",access,note)
        if e:add("fact_evidence","fe-"+id,id,e)
    fact("gold-ocr","player-a","economy.gold","pA",100,115,100,"observed","known",1,.55,"pov","Mock OCR misread 1O as 1.","frame-100")
    fact("gold-review","player-a","economy.gold","pA",100,115,100,"annotated","known",10,None,"pov","Independent reading of the same mock frame.","frame-100")
    fact("gold-b","player-b","economy.gold","pB",300,301,300,"observed","known",42,None,"pov",None,"frame-300")
    fact("shop-hidden","shop-a","shop.slot.champion","pA",150,151,150,"observed","not_visible",None,None,"pov","Mock overlay obscures shop.","frame-150")
    fact("item-loose","item-a","item.location","pA",100,101,100,"observed","known",{"zone":"bench"},None,"pov",None,"frame-100")
    fact("item-equip","item-a","item.location","pA",200,201,200,"annotated","known",{"zone":"equipped","holder":"unit-a"},None,"pov",None,"frame-200")
    fact("item-transition","item-a","item.transfer_observed","pA",200,201,200,"derived","known",True,None,"pov",None,None)
    fact("place","player-a","outcome.placement",None,900,1000,None,"api_reported","known",2,None,"retrospective",None,"api-final")
    for idx,id in enumerate(["item-loose","item-equip"]):add("lineage","line-"+str(idx),id,"item-transition","Compare independently evidenced locations.")
    add("relations","gold-conflict","gold-ocr","gold-review","conflicts","Different readings of the same frame. Preserve both; do not average.")
    add("events","evt-equip","game-A","r1","pA","item.equip","player-a","unit-a","item-a",101,200,200,"inferred",None,"run-v1","pov")
    add("event_evidence","ee-1","evt-equip","frame-200")
    for i,f in enumerate(["item-loose","item-equip"]):add("event_inputs","ei-"+str(i),"evt-equip",f)
    dump(ex/"release.json",d)
if __name__=="__main__":make()

