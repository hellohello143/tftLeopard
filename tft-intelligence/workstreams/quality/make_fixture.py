"""Create artificial labels and predictions; these are NOT measurements of gameplay."""
import json
from pathlib import Path
rows=[]
def add(id,t,g,p,confidence=None,vis='observable',group='A'):
    r={'id':'syn:'+id,'group':'synthetic-match-'+group,'source_family':'synthetic-upload-'+group,
       'content_cluster':'synthetic-cluster-'+group,'split':{'A':'dev','B':'test','C':'holdout'}[group],
       'task':t,'gold':g,'prediction':p,'visibility':vis,'strata':{'pov':{'A':'player','B':'broadcast','C':'spectator'}[group],'patch':'SYNTHETIC','language':'en'}}
    if confidence is not None:r['confidence']=confidence
    rows.append(r)
def box(name,b,s=None):
    d={'label':name,'box':b}
    if s is not None:d['score']=s
    return d
def event(n,t,s=None,sub='syn:u1'):
    d={'label':n,'subject':sub,'time_ms':t}
    if s is not None:d['score']=s
    return d
add('hud','ocr','42','42',.95)
add('round','ocr','3-2','3-7',.72,group='B')
add('gold','ocr','18',None,group='C')
add('blur','ocr',None,None,vis='unreadable')
add('fakegold','ocr',None,'32',.8,vis='off_screen',group='B')
a=[.1,.1,.2,.2];b=[.4,.4,.5,.5]
add('box','detection',[box('component',a),box('artifact',b)],[box('component',a,.99),box('component',a,.92),box('wrong_tier',b,.85)])
add('box2','detection',[],[box('artifact',b,.2)],group='C')
add('box3','detection',None,[box('artifact',b,.9)],vis='occluded',group='B')
add('evt','event',[event('equip',1000),event('unequip',2000)],[event('equip',1200,.99),event('equip',1050,.9),event('unequip',2700,.9)])
add('evt2','event',[event('equip',1000,sub='syn:u2')],[event('equip',1000,.99)],group='B')
add('evt3','event',None,[],vis='ambiguous',group='C')
add('a1','answer','syn:component_a','syn:component_a',.9)
add('a2','answer','syn:special_b','syn:base_b',.95,group='B')
add('a3','answer','syn:base_c',None,group='C')
add('a4','answer',None,None,vis='not_applicable',group='B')
add('a5','answer',None,'syn:made_up',.9,vis='ambiguous',group='C')
out=Path(__file__).resolve().parent/'fixtures'/'synthetic_eval.json'
out.write_text(json.dumps({'format':'tft-eval/1','origin':'synthetic','notice':'Hand-authored regression cases; NOT model outputs, player data, gameplay, or ground-truth performance.','units':rows},indent=2)+'\n')
