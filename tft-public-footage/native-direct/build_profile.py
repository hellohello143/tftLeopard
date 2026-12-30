"""Geometry-only current source layout development profile. No heldout labels/pixels/values."""
import pathlib,json,hashlib,collections
P=pathlib.Path(__file__).resolve().parent;W=P.parent.parent;D=W/'tft-vnext-train/modern-hud-qa/private';files=[D/'highres-dev-geometry-only.json',D/'official-geometry-only.json'];fields=('phase.round_raw','lobby.level','economy.gold');h={f:[] for f in fields}
for i,p in enumerate(files):
 m=json.loads(p.read_text());
 for r in m['rows']:
  if i==0:assert r['partition'] in ('dev','development')
  if r['tight_roi_xyxy'] is None:continue
  assert r.get('active_gameplay_rect_approx',[0,0,1280,720])==[0,0,1280,720];f=r['field'];b=r['tight_roi_xyxy']
  if b not in h[f]:h[f].append(b)
# Represent hands-on source geometry ranges, not private source-specific rows/IDs.
profile={'id':'direct-modern-1280x720-r1','geometry_manifest_hashes':[hashlib.sha256(p.read_bytes()).hexdigest() for p in files],'native_viewport':[0,0,1280,720],'glyph_hypotheses':h,'scope':'9 live dev and separate 16 official staged geometry-only development illustrations; no preview pixel training, no numeric labels, no holdout source input','panel_geometry':'left control column + 5 card positions, top rail approximately y580-604, bottom aligned; procedural geometry score only','source_truth':'no current normal gameplay representativeness claim'};(P/'private/direct-profile.json').write_text(json.dumps(profile,indent=2)+'\n');print({k:len(v) for k,v in h.items()},hashlib.sha256((P/'private/direct-profile.json').read_bytes()).hexdigest())
