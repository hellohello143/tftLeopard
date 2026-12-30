"""Old source-only selected panel literal + portrait diagnostic."""
import json,time
from pathlib import Path
from PIL import Image
from selected_panel_literal_candidate import PanelLiteral,ROOT
from shop_evidence_cascade import sha,normalize,pct
def main():
 a=ROOT.parent/'modern-global-acquisition/private';pairs=json.loads((ROOT/'private/named-resolution-pairs-frozen.json').read_text())['rows'];src=[]
 for s in pairs:
  src.append((a/'luna-twitch-named-upgrades'/s['high_file'],s['high_sha'],s['printed_name'],[1114,119,1280,550]))
 p=a/'luna-twitch-phoenixaa-items/PRIVATE-consensus-phoenixaa-review.json';r=json.loads(p.read_text())['rows'][2];src.append((a/r['source_dir']/r['source_file'],r['source_sha256'],r['selected_panel']['printed_name'],r['selected_panel']['panel_outer_xyxy']))
 m=PanelLiteral();out=[];times=[]
 try:
  for p,h,name,b in src:
   assert sha(p.read_bytes())==h;im=Image.open(p).convert('RGB');t=time.perf_counter_ns();o=m.candidate(im,h,{'source_sha256':h,'reviewed_visible_detail_panel':True,'panel_outer_xyxy':b},'en_US');times.append((time.perf_counter_ns()-t)/1e6)
   lit=o['literal_text_candidate'];ident=o['corroborated_reference_candidate'];out.append((name,lit,ident,o['status']))
 finally:m.close()
 result={'source_stills':len(out),'literal_exact':sum(y is not None and normalize(x)==normalize(y)for x,y,_,_ in out),'literal_nonmatching':sum(y is not None and normalize(x)!=normalize(y)for x,y,_,_ in out),'literal_withheld':sum(y is None for _,y,_,_ in out),'corroborated_reference_candidates':sum(i is not None for _,_,i,_ in out),'warm_candidate_p95_ms':pct(times,95),'trusted_identity_assignments':0,'scope':'Previously used selected-panel source stills only, repeated high-resolution body diagnostics and reviewed Phoenixaa; no independent new panel accuracy. Exact source-local panel/portrait candidate agreement, no canonical identity, body link or sell cost inference. Source rows and OCR text not exported.'}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-SELECTED-PANEL-LITERAL-DEV-AGGREGATE.json').open('x')as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
