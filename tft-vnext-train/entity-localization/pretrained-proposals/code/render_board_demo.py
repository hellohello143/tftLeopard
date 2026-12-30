"""Private post-prediction visual audit. Draws exact source boxes, no image generation or altered gameplay pixels.
All identities unknown; identity shortlist from actual predicted crop only.
"""
from pathlib import Path
import csv,json,zipfile,hashlib
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image,ImageDraw,ImageFont
from propose import ROOT,T,E,iou,sha
P=Path(__file__).resolve().parent;I=T/'current-set19-identity';S=T/'modern-global-acquisition/private';O=ROOT/'overlay-private'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False):return ImageFont.truetype(BOLD if b else FONT,n)
C={'bg':'#10191f','panel':'#1b2930','fg':'#f4f6f5','muted':'#a8b9bb','teal':'#44e1b0','pink':'#ff7bba','amber':'#f6c96a','rule':'#35505a'}
def label(draw,x,y,t,color,size=18):
 f=font(size,True);bb=draw.textbbox((0,0),t,font=f);w=bb[2]+10;h=size+8;x=int(max(1,x));y=int(max(1,y));draw.rounded_rectangle((x,y,x+w,y+h),radius=4,fill=(15,24,28,235),outline=color,width=1);draw.text((x+5,y+2),t,font=f,fill=color)
def dashed(draw,b,color,width=3):
 a=np.round(b).astype(int);x0,y0,x1,y1=a
 for x in range(x0,x1,14):
  draw.line((x,y0,min(x+8,x1),y0),fill=color,width=width);draw.line((x,y1,min(x+8,x1),y1),fill=color,width=width)
 for y in range(y0,y1,14):
  draw.line((x0,y,x0,min(y+8,y1)),fill=color,width=width);draw.line((x1,y,x1,min(y+8,y1)),fill=color,width=width)
def matching(pred,gt):
 a=iou(np.asarray(pred).reshape(-1,1,4),np.asarray(gt).reshape(1,-1,4))
 i,j=linear_sum_assignment((a>=.5)*(max(len(pred),len(gt))+1+a),maximize=True)
 return {int(x):(int(y),float(a[x,y])) for x,y in zip(i,j) if a[x,y]>=.5}
def ell(t,n=36):return t if len(t)<=n else t[:n-1]+'…'
def main():
 d=json.loads((O/'full-board-predictions.json').read_text());ref={q['source_sha256']:q for q in json.loads((E/'native-body-v3/private/predeclared-18-reference-normalized.json').read_text())['rows']}
 names={r['canonical_id']:r['display_name_en_US'] for r in json.loads((I/'catalog.json').read_text())['rows']}
 reports=[];allcsv=[];outputs=[]
 for row in d['rows']:
  source=S/row['source_file'];assert sha(source)==row['source_sha256'];im=Image.open(source).convert('RGB');W,H=im.size;gt=ref[row['source_sha256']]['boxes'];pred=row['candidates'];pb=[q['source_body_xyxy'] for q in pred];pairs=matching(pb,gt);matched={y for y,_ in pairs.values()}
  title='Own-HUD board' if row['selection_order']==0 else 'Crowded combat board'
  # Two vertical source-native views. Manual references in aqua; proposal statuses separate.
  manual=im.copy().convert('RGBA');pim=im.copy().convert('RGBA');md=ImageDraw.Draw(manual,'RGBA');pd=ImageDraw.Draw(pim,'RGBA')
  for j,b in enumerate(gt):
   md.rectangle(tuple(b),outline=C['teal'],width=3);label(md,b[0],b[1]-23,f'B{j+1:02d}',C['teal'],15)
   if j not in matched:dashed(pd,b,C['amber']);label(pd,b[0],b[3]-21,'MISS',C['amber'],13)
  # Draw not-matched proposals first to ensure confirmed matches remain visible.
  for i in sorted(range(len(pred)),key=lambda k:k in pairs):
   q=pred[i];b=q['source_body_xyxy'];color=C['teal'] if i in pairs else C['pink'];pd.rectangle(tuple(b),outline=color,width=3 if i in pairs else 2)
   label(pd,b[0],b[1]-18,q['candidate_id'],color,12)
  # Under panel, list actual top3 for matched predictions; all other shortlists in private CSV.
  entries=[]
  for i,q in enumerate(pred):
   r=q['dino']['logistic'];a=r['top3'];top=' / '.join(names.get(v['canonical_id'],v['canonical_id']) for v in a);match=pairs.get(i)
   if match is not None:entries.append((q['candidate_id'],f'B{match[0]+1:02d}',match[1],top,r['synthetic_gate_would_admit']))
   allcsv.append(dict(sample=row['selection_order'],candidate_id=q['candidate_id'],proposal_kind=q['proposal_kind'],source_roi=json.dumps(q['source_crop_xyxy']),match_status='IoU>=0.5 matched visible body' if match else 'unmatched proposal (reference incomplete)',manual_box_id=f'B{match[0]+1:02d}' if match else '',iou=round(match[1],4) if match else '',identity_status='UNKNOWN / REVIEW',dino_logistic_top3=' | '.join(f"{v['canonical_id']} ({names.get(v['canonical_id'],v['canonical_id'])}, {v['score']:.4f})" for v in a),dino_nearest_top3=' | '.join(f"{v['canonical_id']} ({v['score']:.4f})" for v in q['dino']['dino']['top3']),mobilenet_logistic_top3=' | '.join(f"{v['canonical_id']} ({v['score']:.4f})" for v in q['mobilenet']['logistic']['top3']),synthetic_gate_only=r['synthetic_gate_would_admit']))
  panel_top=164;gap=40;manual_y=panel_top+46;pred_top=manual_y+H+gap;pred_y=pred_top+46;info_top=pred_y+H+52;h=info_top+max(1,len(entries))*34+200
  canvas=Image.new('RGB',(W+64,h),C['bg']);D=ImageDraw.Draw(canvas)
  D.text((32,25),'TFT LEOPARD / OFFLINE VISION AUDIT',font=font(23,True),fill=C['teal']);D.text((32,65),title,font=font(32,True),fill=C['fg'])
  D.text((32,110),f'{len(gt)} reviewed bodies  •  {len(pred)} predicted proposals  •  {len(pairs)} matched  •  {len(gt)-len(pairs)} missed',font=font(22),fill=C['fg'])
  D.text((32,panel_top),'01  MANUAL AGENT REVIEW  /  visible coarse body boxes only',font=font(19,True),fill=C['teal']);canvas.paste(manual.convert('RGB'),(32,manual_y))
  D.text((32,pred_top),'02  ACTUAL MODEL  /  frozen marker + DINO top40 proposals',font=font(19,True),fill=C['fg'])
  canvas.paste(pim.convert('RGB'),(32,pred_y))
  y=pred_y+H+15;D.text((32,y),'MATCHED',font=font(15,True),fill=C['teal']);D.text((185,y),'UNMATCHED PROPOSAL',font=font(15,True),fill=C['pink']);D.text((420,y),'MISSED REVIEW BOX',font=font(15,True),fill=C['amber']);D.text((710,y),'Box labels Pxx → candidate table',font=font(15),fill=C['muted'])
  D.text((32,info_top),'03  IDENTITY SHORTLIST / ACTUAL MATCHED PREDICTED CROPS',font=font(20,True),fill=C['fg']);D.text((32,info_top+31),'Unconfirmed model suggestions, not unit names. All body identity labels remain UNKNOWN.',font=font(16),fill=C['muted'])
  y=info_top+65
  for p,b,iv,t,gate in entries:
   D.rectangle((32,y,W+32,y+31),fill=C['panel'] if int((y-info_top)//34)%2 else C['bg'])
   D.text((40,y+5),f'{p} ↔ {b}   IoU {iv:.2f}',font=font(16,True),fill=C['teal'])
   D.text((265,y+5),ell(t,72),font=font(16),fill=C['fg'])
   D.text((W-125,y+5),'UNKNOWN',font=font(15,True),fill=C['amber']);y+=34
  if not entries:D.text((32,y),'No reviewed box matched; all candidate shortlists are unconfirmed.',font=font(17),fill=C['amber']);y+=34
  timing=row['timing_ms'];D.text((32,y+15),f"Actual decoded full board runtime: {timing['pipeline_warm_full_board']/1000:.2f}s",font=font(21,True),fill=C['fg'])
  D.text((32,y+44),f"marker {timing['marker']:.0f} ms  +  patch {timing['dino_patch']:.0f} ms  +  DINO ID {timing['identity_dino']:.0f} ms  +  Mobile ID {timing['identity_mobilenet']:.0f} ms",font=font(15),fill=C['muted'])
  D.text((32,y+70),'Private static 1280×720 preview; patch/match unverified, coarse incomplete reference. Unmatched ≠ confirmed false unit.',font=font(15),fill=C['muted'])
  D.text((32,y+94),'No identity ground truth available. No claim of identity accuracy or accepted game state.',font=font(15,True),fill=C['amber'])
  fname=O/('01-own-board-audit.png' if row['selection_order']==0 else '02-crowded-board-audit.png');canvas.save(fname,optimize=True);outputs.append(fname)
  reports.append(dict(sample_index=row['selection_order'],scope=title,review_boxes=len(gt),predicted_proposals=len(pred),matched=len(pairs),missed=len(gt)-len(pairs),unmatched_proposals=len(pred)-len(pairs),label_relative_precision=len(pairs)/len(pred) if pred else 0.,label_relative_recall=len(pairs)/len(gt) if gt else 0.,trusted_identities=0,manual_identity_truth_slots=0,synthetic_gate_would_admit_dino_logistic=sum(q['dino']['logistic']['synthetic_gate_would_admit'] for q in pred),timings_ms=timing))
 f=O/'candidate-shortlists.csv'
 with f.open('w',newline='') as w:
  writer=csv.DictWriter(w,fieldnames=list(allcsv[0]));writer.writeheader();writer.writerows(allcsv)
 outputs.append(f)
 scope=O/'PRIVATE-README.txt';scope.write_text('PRIVATE OWNER-ONLY OFFLINE VISUAL DIAGNOSTIC\n\nTwo predeclared representative frames from the reviewed 18-source development cohort. The left/first view shows manually annotated coarse visible body boxes (agent-reviewed); the second is actual model proposals plus missed references. Incomplete references mean unmatched proposals are not confirmed false positives. All model identities remain unknown, even if a synthetic threshold would admit; the CSV is a research shortlist, not facts. No manual identity ground truth was available for these two frames. Source previews were used privately; do not publicly redistribute this archive.\n');outputs.append(scope)
 agg={'scope':'Two preselected representative source-preview development demonstrations, not heldout or independently verified game/patch. Actual full-frame model proposals and crop-first ranking; labels used only afterward. No per-source names/URLs/image/labels released. Unmatched references incomplete.','samples':reports,'oracle_identity_accuracy':None,'why_no_identity_accuracy':'all body identity reference slots null; top-K candidate IDs remain untrusted','model_initialization_ms':d['model_initialization_ms']}
 (ROOT/'public/full-board-demo-aggregate.json').write_text(json.dumps(agg,indent=2)+'\n');outputs.append(O/'full-board-predictions.json')
 z=O/'TFT-Leopard-Private-Multi-Unit-Demo.zip'
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as o:
  for f in outputs:o.write(f,f.name)
 print(json.dumps(agg,indent=2));print('zip',z,sha(z),z.stat().st_size)
if __name__=='__main__':main()
