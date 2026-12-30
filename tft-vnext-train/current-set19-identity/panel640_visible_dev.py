"""Old paired 640 source development literal/portrait wrapper check only."""
import json,time
from PIL import Image
from selected_panel_literal_candidate import PanelLiteral,ROOT
from panel640_visible_evidence_candidate import panel640_candidates
from shop_evidence_cascade import sha,normalize,pct
def main():
 a=ROOT.parent/'modern-global-acquisition/private';pairs=json.loads((ROOT/'private/named-resolution-pairs-frozen.json').read_text())['rows'];m=PanelLiteral();rows=[];times=[]
 try:
  for s in pairs:
   p=a/s['low_file'];h=s['low_sha'];assert sha(p.read_bytes())==h
   im=Image.open(p).convert('RGB');assert im.size==(640,360)
   review={'source_sha256':h,'reviewed_visible_detail_panel':True,'panel_outer_xyxy':[557,60,640,275],'literal_name_visibility':'complete_visible','portrait_visibility':'complete_visible','header_visibility':'unknown'}
   t=time.perf_counter_ns();o=panel640_candidates(im,h,review,'en_US',m);times.append((time.perf_counter_ns()-t)/1e6);r=o['panel_literal'];assert o['body_association_verified'] is False and o['canonical_identity'] is None
   y=s['printed_name'];ids={k for k,ls in m.alias.items() if 'en_US'in ls and normalize(ls['en_US'])==normalize(y)};assert len(ids)==1
   rows.append((y,next(iter(ids)),r['literal_text_candidate'],r['portrait_art_candidate'],r['corroborated_reference_candidate']))
 finally:m.close()
 result={'old_repeated_640_sources':len(rows),'literal_exact':sum(r[2] is not None and normalize(r[0])==normalize(r[2])for r in rows),'literal_wrong':sum(r[2] is not None and normalize(r[0])!=normalize(r[2])for r in rows),'literal_withheld':sum(r[2] is None for r in rows),'portrait_correct_candidate':sum(r[1]==r[3]for r in rows),'portrait_wrong_candidate':sum(r[3] not in (None,r[1])for r in rows),'corroborated_correct_candidate':sum(r[1]==r[4]for r in rows),'corroborated_wrong_candidate':sum(r[4] not in (None,r[1])for r in rows),'warm_candidate_p95_ms':pct(times,95),'trusted_identity_assignments':0,'scope':'Three old already-used paired 640 previews only. Standard reviewed profile and names previously known; no fresh accuracy. Literal and portrait regions complete for review, header count and equipment not reviewed in this development run and not inferred. No body link, extracted row, raw text or canonical assignment. Generated 640 controls separately.'}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-PANEL640-VISIBILITY-DEV-AGGREGATE.json').open('x')as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
