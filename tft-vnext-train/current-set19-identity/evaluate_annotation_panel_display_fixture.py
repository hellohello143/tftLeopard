"""Generated-only command-line review to agent-input manifest smoke."""
import json,subprocess,sys,tempfile,time
from pathlib import Path
from annotation_review import sha
from annotation_panel_display import PacketSession
from test_annotation_panel_display import Fixture
from test_panel1280_visible_evidence_candidate import Engine
from panel1280_source_contract import run_source
from selected_panel_evidence import export_selected_panel

def main():
 with tempfile.TemporaryDirectory()as temp:
  base=Path(temp);f=Fixture(base);x=f.review('review-one');y=f.review('review-two',1);script=Path(__file__).with_name('annotation_panel_display.py');prefix=[sys.executable,str(script),'--base',temp,'--manifest',str(f.manifest)]
  def run(*args):return subprocess.check_output(prefix+list(map(str,args)),text=True).strip()
  template=base/'unknown-template.json';run('template','--slot',0,'--slot',1,'--slot',2,'--output',template);q=json.loads(template.read_text());assert not q['slot_layout']['complete_expected_layout_reviewed'] and all(z['visibility']=='unknown'for z in q['slots'])
  a=base/'left-draft.json';b=base/'right-draft.json';a.write_text(json.dumps(f.draft()));b.write_text(json.dumps(f.draft(1)));l=base/'left-display.json';r=base/'right-display.json'
  assert run('record','--review',x,'--draft',a,'--output',l)==sha(l.read_bytes());assert run('record','--review',y,'--draft',b,'--output',r)==sha(r.read_bytes())
  packet=base/'packet.json';assert run('compare','--left-review',x,'--left-display',l,'--right-review',y,'--right-display',r,'--locale','en_US','--output',packet)==sha(packet.read_bytes());candidate=base/'candidate.json';assert run('compile','--packet',packet,'--output',candidate)==sha(candidate.read_bytes())
  p=json.loads(packet.read_text());c=json.loads(candidate.read_text());row=c['rows'][0];g=run_source(f.source,f.source_hash,row['reviewed_panel'],row['locale'],Engine());assert g['equipment_display']['complete_visible_group'] and g['equipment_display']['reviewed_visible_icon_count']==2 and g['canonical_identity']is None
  _,graph=export_selected_panel(f.source,f.source_hash,p['selected_panel_evidence_record'],locator='generated-local-panel',group_key='creator',private=True);assert {x['kind']for x in graph['visual_observations']}=={'printed_panel_name','visible_panel_star_pips','visible_item_square_count'} and graph['canonical_identity']is None
  assert len(c['rows'])==1 and c['source_groups']==1 and c['declared_distinct_scenes']==1
 print(json.dumps({'fixture_source_stills':1,'real_gameplay_sources':0,'manual_review_records':2,'display_review_records':2,'candidate_manifest_rows':1,'record_compare_compile_cli_roundtrip':'passed','source_and_review_document_sha_revalidated':True,'stricter_panel_contract_accepts_agreed_slots':True,'atlas_literal_header_display_graph_valid':True,'canonical_identity_assignments':0,'actual_vision_model_runs':0,'scope':'Original generated panel image and manually injected fixture labels, fake engine only for adapter shape. CLI review records, consensus and agent manifest compatibility; no source acquisition, model accuracy, item identity or runtime claim.'},indent=2))
if __name__=='__main__':main()
