"""Reviewed-panel-gated literal OCR and frozen portrait agreement candidate.

No automatic panel detection, no body association, no canonical unit fact.
Latin locale exact aliases only; ambiguous variants never resolved by art.
"""
import json
from shop_source_evidence import roi,digest
from auto_shop_geometry import native_xyxy
from shop_evidence_cascade import ROOT,LineOCR,normalize,ReferenceMatcher
SUPPORTED={'en_US','fr_FR','es_ES','pt_BR','de_DE'}
class PanelLiteral:
 def __init__(self):
  self.ocr=LineOCR();ca=json.loads((ROOT/'catalog.json').read_text());self.matcher=ReferenceMatcher(ca,ROOT/'private')
  self.th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold'];self.alias=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows']
 def close(self):self.ocr.close()
 def candidate(self,im,source_sha256,reviewed_panel,locale):
  if not digest(source_sha256):raise ValueError('source digest')
  result={'source_sha256':source_sha256,'literal_text_candidate':None,'portrait_art_candidate':None,'corroborated_reference_candidate':None,'canonical_identity':None,'body_association':None,'name_roi':None,'portrait_roi':None,'status':'unreviewed_panel'}
  if not isinstance(reviewed_panel,dict) or reviewed_panel.get('source_sha256')!=source_sha256 or reviewed_panel.get('reviewed_visible_detail_panel') is not True:return result
  w,h=im.size
  if (w,h) not in ((1280,720),(640,360)):return result|{'status':'unsupported_native_profile'}
  locale=locale.replace('-','_') if isinstance(locale,str) else None
  # Full standard profile in actual source pixels, no arbitrary reposition.
  panel=roi(im,reviewed_panel.get('panel_outer_xyxy'))
  nominal=native_xyxy((1114,119,1280,550),w,h);b=panel['bbox_xyxy_px']
  if abs(b[0]-nominal[0])>10*w/1280 or abs(b[1]-nominal[1])>14*h/720 or abs(b[2]-nominal[2])>4*w/1280:return result|{'status':'unsupported_panel_profile'}
  art=native_xyxy((1120,136,1280,230),w,h);name=native_xyxy((1122,231,1246,250),w,h)
  result['portrait_roi']=roi(im,art);result['name_roi']=roi(im,name)
  m=self.matcher.predict(im.crop(art),self.th);result['portrait_art_candidate']=m['canonical_id']
  if locale not in SUPPORTED:return result|{'status':'unsupported_literal_locale'}
  text=self.ocr.read(im.crop(name))
  if not text:return result|{'status':'literal_ocr_withheld'}
  result['literal_text_candidate']=text
  key=normalize(text)
  matches={i for i,ls in self.alias.items() if locale in ls and normalize(ls[locale])==key}
  if len(matches)!=1:return result|{'status':'unmapped_or_ambiguous_literal'}
  ident=next(iter(matches))
  # Agreement requires the original frozen gate, not only top-ranked art.
  if m['canonical_id']!=ident:return result|{'status':'portrait_literal_disagreement_or_withheld'}
  result['corroborated_reference_candidate']=ident
  return result|{'status':'corroborated_review_candidate'}
