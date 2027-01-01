#!/usr/bin/env python3
"""JSON tool-call adapter. Host sets DB/game/POV/cutoff; model provides only operation arguments."""
import argparse,json,sqlite3,sys
from pathlib import Path
from tftdb import open_db,inspect,state,timeline,evidence,js
from checks import require,Invalid
ID={"type":"string","minLength":1,"maxLength":128}
def object_(props):return {"type":"object","properties":props,"required":list(props),"additionalProperties":False}
OPS=[
 ("state_at","decision","What this bound player could know at an elapsed game millisecond; keeps conflicting claims.",object_({"at_ms":{"type":"integer","minimum":0}})),
 ("events_to","decision","Interval events fully evidenced from the bound player perspective by this game millisecond.",object_({"at_ms":{"type":"integer","minimum":0}})),
 ("describe_release","research","Inspect table counts, labels, provenance modes and split coverage. Research use only.",object_({})),
 ("trace_evidence","research","Trace a fact or event to upstream facts, source digest and exact evidence spans. Research use only.",object_({"kind":{"type":"string","enum":["fact","event"]},"id":ID}))]
def registry():return {"adapter":"JSON-in, JSON-out (not an MCP server)","version":"1.0","tools":[{"name":n,"description":s,"scope":scope,"inputSchema":spec} for n,scope,s,spec in OPS]}
def dispatch(db,msg,mode,game=None,pov=None,cutoff=None):
    require(type(msg) is dict and set(msg)=={"name","arguments"},"expected name and arguments")
    op=next((x for x in OPS if x[0]==msg["name"]),None);require(op is not None,"unknown tool")
    name,scope,_,schema=op;args=msg["arguments"];require(type(args) is dict and set(args)==set(schema["required"]),"bad arguments")
    if scope=="research":
        require(mode=="research","research tools blocked in decision mode")
        if name=="describe_release":return inspect(db)
        require(args["kind"] in ("fact","event") and type(args["id"]) is str and 0<len(args["id"])<=128,"invalid claim")
        return evidence(db,args["kind"],args["id"])
    require(game is not None and pov is not None and type(cutoff) is int and cutoff>=0,"host must bind game, POV and cutoff")
    t=args["at_ms"];require(type(t) is int and 0<=t<=cutoff,"outside host-bound cutoff")
    return (state if name=="state_at" else timeline)(db,game,pov,t)
def unique_pairs(pairs):
    obj={}
    for key,value in pairs:
        require(key not in obj,"duplicate JSON tool request key")
        obj[key]=value
    return obj
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--list",action="store_true");p.add_argument("--db");p.add_argument("--mode",choices=["decision","research"],default="decision");p.add_argument("--game");p.add_argument("--pov");p.add_argument("--cutoff",type=int);o=p.parse_args()
    if o.list:print(js(registry()));return
    require(o.db,"host must bind database");db=open_db(o.db)
    try:print(js({"result":dispatch(db,json.load(sys.stdin,object_pairs_hook=unique_pairs),o.mode,o.game,o.pov,o.cutoff)}))
    finally:db.close()
if __name__=="__main__":
    try:main()
    except (ValueError,KeyError,OSError,sqlite3.Error) as e:print(js({"error":str(e)}),file=sys.stderr);sys.exit(2)

