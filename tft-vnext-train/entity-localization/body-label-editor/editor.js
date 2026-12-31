(function() {
'use strict';
const G=BodyGeometry,$=id=>document.getElementById(id),canvas=$('raster'),ctx=canvas.getContext('2d');
let d=null,size=null,bitmap=null,sourceID=null,hash=null,mode='bodies',selected=null,start=null,pending=null,history=[],dirty=false,busy=false;
const coords=['left','top','right','bottom'],modeNames={bodies:'Actor box',ignore_regions:'Ignore box',region:'Review region'};
function say(message,error=false){$('status').textContent=message;$('status').classList.toggle('error',error)}
function guard(fn){return function(...args){try{fn(...args)}catch(err){say(err.message,true)}}}
function clearAttest(){ $('exhaustive').checked=false;$('empty').checked=false;}
function push(next) {
  history.push(G.copy(d));if(history.length>100)history.shift();
  d=next;dirty=true;clearAttest();render();
}
function drawBox(b,color,label) {
  const scale=Math.max(.5,size[0]/Math.max(1,canvas.getBoundingClientRect().width));
  ctx.strokeStyle=color;ctx.lineWidth=2*scale;ctx.strokeRect(b[0],b[1],b[2]-b[0],b[3]-b[1]);
  ctx.font=Math.max(11,12*scale)+'px system-ui';let tw=ctx.measureText(label).width;
  let y=Math.max(0,b[1]-17*scale);ctx.fillStyle='#0b1117';ctx.fillRect(b[0],y,tw+6*scale,17*scale);
  ctx.fillStyle=color;ctx.fillText(label,b[0]+3*scale,y+12*scale);
}
function readBox(){return coords.map(id=>$(id).value===''?NaN:Number($(id).value))}
function setBox(b){pending=b?b.slice():null;coords.forEach((id,i)=>$(id).value=b?String(b[i]):'');redraw()}
function activeBox(){return selected===null?null:d[mode]?.[selected]}
function resetInspector(){$('kind').value='visible_actor';$('visibility').value='clear';$('zone').value='unknown';$('neutral').value='';$('reason').value='occluded'}
function newMode(value) {
  mode=value;selected=null;resetInspector();setBox(value==='region'?d.review_region:null);render();
}
function selectExisting(v) {
  if(!v){newMode('bodies');return}
  let [c,index]=v.split(':');mode=c;selected=Number(index);const z=activeBox();if(!z)throw Error('Annotation not found');
  setBox(z.bbox_xyxy_px);
  if(c==='bodies'){$('kind').value=z.kind;$('visibility').value=z.visibility;$('zone').value=z.zone_hint;$('neutral').value=z.neutral_evidence_note||''}
  else $('reason').value=z.reason;
  render();
}
function redraw() {
  if(!d||!bitmap)return;
  ctx.drawImage(bitmap,0,0);
  drawBox(d.review_region,'#9ce7cf','checked region');
  d.bodies.forEach((z,i)=>drawBox(z.bbox_xyxy_px,'#a4ccff','actor '+(i+1)));
  d.ignore_regions.forEach((z,i)=>drawBox(z.bbox_xyxy_px,'#f3ca91','ignore '+(i+1)));
  if(G.box(pending,size))drawBox(pending,'#ffffff','pending');
  $('drawingInfo').textContent=pending?'Pending: ['+pending.join(', ')+')':'No pending rectangle';
}
function render() {
  if(!d)return;
  $('scene').value=d.scene;$('regionInfo').textContent='Checked [ '+d.review_region.join(', ')+' )';
  const s=$('saved');s.replaceChildren(new Option('— New annotation —',''));
  d.bodies.forEach((z,i)=>s.append(new Option('Actor '+(i+1)+' · '+z.zone_hint+' · '+z.bbox_xyxy_px.join(','),'bodies:'+i)));
  d.ignore_regions.forEach((z,i)=>s.append(new Option('Ignore '+(i+1)+' · '+z.reason,'ignore_regions:'+i)));
  s.value=selected!==null?mode+':'+selected:'';
  $('modeInfo').textContent=modeNames[mode]+(selected!==null?' · editing '+(selected+1):' · new');
  $('bodyFields').hidden=mode!=='bodies';$('ignoreFields').hidden=mode!=='ignore_regions';
  $('commit').textContent=mode==='region'?'Commit review region':selected===null?'Add rectangle':'Update rectangle';
  $('delete').disabled=selected===null||mode==='region';
  for(const [id,m] of [['bodyMode','bodies'],['ignoreMode','ignore_regions'],['regionMode','region']])$(id).setAttribute('aria-pressed',String(mode===m));
  $('undo').disabled=!history.length;
  $('empty').disabled=!$('exhaustive').checked||d.bodies.length!==0||d.ignore_regions.length!==0;
  redraw();
}
function enable(){
  for(const id of ['bodyMode','ignoreMode','regionMode','undo','scene','fullRegion','commit','exhaustive','export',...coords])$(id).disabled=false;
}
function sha256(bytes) {
  if(!globalThis.crypto?.subtle)throw Error('This browser cannot hash local files securely; use a modern local-file browser');
  return crypto.subtle.digest('SHA-256',bytes).then(h=>Array.from(new Uint8Array(h),v=>v.toString(16).padStart(2,'0')).join(''));
}
async function open() {
  if(busy)return;
  const mf=$('intake').files[0],f=$('source').files[0];
  if(!mf||!f){say('Choose both the exact intake file and native source.',true);return}
  if(dirty&&!window.confirm('Replace the unsaved current geometry draft?'))return;
  busy=true;$('open').disabled=true;
  try{
    if(mf.size>64*1024*1024||f.size>64*1024*1024)throw Error('Local file exceeds intake size bounds');
    const manifest=JSON.parse(await mf.text()),bytes=new Uint8Array(await f.arrayBuffer()),header=G.rasterHeader(bytes);
    const digest=await sha256(bytes),id=G.matchSource(manifest,digest,header.size);
    const url=URL.createObjectURL(new Blob([bytes],{type:header.mime}));let im=new Image();
    try {im.src=url;await im.decode();if(!G.equal([im.naturalWidth,im.naturalHeight],header.size))throw Error('Browser decoded dimensions disagree with exact raster header')}
    finally{URL.revokeObjectURL(url)}
    d=G.make(header.size);size=header.size;bitmap=im;sourceID=id;hash=digest;history=[];dirty=false;start=null;canvas.width=size[0];canvas.height=size[1];
    canvas.hidden=false;$('placeholder').hidden=true;
    $('sourceInfo').textContent='Exact intake match · '+id+' · '+size.join(' × ')+' · SHA-256 '+hash;
    enable();clearAttest();newMode('bodies');say('Verified exact source bytes. No geometry or coverage is inferred.');
  }catch(err){say('Not opened: '+err.message,true)}
  finally{busy=false;$('open').disabled=false}
}
$('open').onclick=open;
function currentPoint(e){return G.point(e.clientX,e.clientY,canvas.getBoundingClientRect(),size)}
canvas.addEventListener('pointerdown',guard(e=>{
  if(!d||e.button!==0||start)return;
  start={id:e.pointerId,xy:currentPoint(e)};canvas.setPointerCapture(e.pointerId);canvas.focus();setBox(null);
}));
canvas.addEventListener('pointermove',guard(e=>{if(start?.id===e.pointerId)setBox(G.drag(start.xy,currentPoint(e),size))}));
canvas.addEventListener('pointerup',guard(e=>{if(start?.id===e.pointerId){setBox(G.drag(start.xy,currentPoint(e),size));start=null}}));
for(const type of ['pointercancel','lostpointercapture'])canvas.addEventListener(type,e=>{if(start?.id===e.pointerId){start=null;setBox(null)}});
$('zoom').onchange=()=>{canvas.style.width=Number($('zoom').value)*100+'%';redraw()};
window.addEventListener('resize',redraw,{passive:true});
for(const [id,value]of [['bodyMode','bodies'],['ignoreMode','ignore_regions'],['regionMode','region']])$(id).onclick=()=>newMode(value);
$('saved').onchange=guard(()=>selectExisting($('saved').value));
$('scene').onchange=guard(()=>{push(G.scene(d,$('scene').value));say('Scene updated; coverage and empty claims cleared.')});
$('fullRegion').onclick=guard(()=>{push(G.region(d,[0,0,...size],size));if(mode==='region')setBox(d.review_region);say('Full native review region selected; coverage still unconfirmed.')});
$('undo').onclick=guard(()=>{
  if(!history.length)return;
  d=history.pop();d.coverage='partial_diagnostic';d.verified_empty_actor_region=false;clearAttest();dirty=true;newMode('bodies');say('Undid last geometry or scene edit; coverage unconfirmed.');
});
for(const id of coords)$(id).oninput=()=>{const b=readBox();pending=G.box(b,size)?b:null;redraw()};
$('commit').onclick=guard(()=>{
  let b=readBox();if(!G.box(b,size))throw Error('Enter nonempty native integer coordinates within the raster');
  let next;
  if(mode==='region')next=G.region(d,b,size);
  else{
    const z=mode==='bodies'?{bbox_xyxy_px:b,kind:$('kind').value,visibility:$('visibility').value,zone_hint:$('zone').value,...($('kind').value==='visible_neutral_actor'?{neutral_evidence_note:$('neutral').value}:{})}:{bbox_xyxy_px:b,reason:$('reason').value};
    if(mode==='bodies'&&d.scene!=='gameplay')throw Error('Select observed gameplay before adding actors');
    next=G.put(d,mode,z,size,selected);
  }
  const editing=selected!==null;push(next);
  if(mode==='region')setBox(d.review_region);else if(editing)setBox(b);else {resetInspector();setBox(null)}
  say('Rectangle committed to the unapproved geometry draft.');
});
$('delete').onclick=guard(()=>{if(selected===null)return;const next=G.remove(d,mode,selected);selected=null;push(next);newMode(mode);say('Deleted selected geometry; coverage unconfirmed.')});
$('exhaustive').onchange=()=>{
  if(!$('exhaustive').checked)$('empty').checked=false;
  if($('exhaustive').checked&&(d.scene==='unknown'||!G.equal(d.review_region,[0,0,...size])||d.ignore_regions.length)){
    clearAttest();say('Exhaustive coverage requires a known full scene with no ignored areas.',true);
  }
  render();
};
$('empty').onchange=()=>{if($('empty').checked&&(d.bodies.length||d.ignore_regions.length||!$('exhaustive').checked))$('empty').checked=false};
$('export').onclick=guard(()=>{
  if(start)throw Error('Finish pointer interaction before export');
  if(coords.some(id=>$(id).value!=='')&&(!pending||selected===null&&mode!=='region'))throw Error('Commit or discard pending rectangle before export');
  if(selected!==null&&(!G.equal(activeBox().bbox_xyxy_px,readBox())||(mode==='bodies'&&($('kind').value!==activeBox().kind||$('visibility').value!==activeBox().visibility||$('zone').value!==activeBox().zone_hint||($('neutral').value!==(activeBox().neutral_evidence_note||''))))||(mode==='ignore_regions'&&$('reason').value!==activeBox().reason)))throw Error('Commit pending annotation edits before export');
  if(mode==='region'&&coords.some(id=>$(id).value!=='')&&!G.equal(d.review_region,readBox()))throw Error('Commit pending review region before export');
  const reviewed=G.attest(d,size,$('exhaustive').checked,$('empty').checked);
  const output=G.draft(reviewed,size);
  const url=URL.createObjectURL(new Blob([JSON.stringify(output,null,2)+'\n'],{type:'application/json'})),a=document.createElement('a');a.href=url;
  a.download='geometry-'+sourceID.replace(/[^A-Za-z0-9_.-]/g,'_').slice(0,100)+'.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  dirty=false;say('Geometry-only draft download requested. Record separately with source ID '+sourceID+' and reviewed intake.');
});
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
})();
