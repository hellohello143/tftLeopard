'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),G=require('./geometry.js');
const size=[1280,720];
const actor=(bbox=[10,20,30,40],zone='field')=>({bbox_xyxy_px:bbox,kind:'visible_actor',visibility:'clear',zone_hint:zone});
const unresolved=(bbox=[50,60,70,80])=>({bbox_xyxy_px:bbox,reason:'occluded'});
function source(){return G.scene(G.make(size),'gameplay')}
test('responsive and scrolled half-open native coordinates',()=>{
  const rect={left:14.125,top:-37.875,width:399.5,height:224.71875};
  const client=(x,y)=>[rect.left+x*rect.width/1280,rect.top+y*rect.height/720];
  const a=G.point(...client(20,30),rect,size),b=G.point(...client(200,300),rect,size);
  assert.deepEqual(G.drag(a,b,size),[20,30,200,300]);assert.deepEqual(G.drag(b,a,size),[20,30,200,300]);
});
test('clamp canvas edges including half-open right/bottom and fractional pointer',()=>{
  const rect={left:5,top:3,width:640,height:360};
  assert.deepEqual(G.point(-40,-40,rect,size),[0,0]);assert.deepEqual(G.point(1000,1000,rect,size),size);
  assert.deepEqual(G.drag([1.3,2.7],[1279.1,719.9],size),[1,2,1280,720]);
  assert.equal(G.drag([2,3],[2,4],size),null);assert.equal(G.drag([1,1],[1,1],size),null);
});
test('box validity and overbounds',()=>{
  for(const b of [[0,0,1281,720],[1,2,1,4],[-1,0,2,2],[1.5,2,3,4],[0,0,1]])assert.equal(G.box(b,size),false);
  assert.equal(G.box([0,0,1280,720],size),true);
});
test('new draft no labels no empty no coverage inference',()=>{
  const d=G.make(size);assert.equal(d.scene,'unknown');assert.equal(d.coverage,'partial_diagnostic');assert.equal(d.verified_empty_actor_region,false);assert.throws(()=>G.draft(d,size),/scene/);
});
test('create update delete are immutable, reset coverage',()=>{
  let a=G.put(source(),'bodies',actor(),size),b=G.attest(a,size,true,false),c=G.put(b,'bodies',actor([12,20,31,42]),size,0);
  assert.deepEqual(b.bodies[0].bbox_xyxy_px,[10,20,30,40]);assert.equal(c.coverage,'partial_diagnostic');
  assert.equal(c.bodies.length,1);assert.equal(G.remove(c,'bodies',0).bodies.length,0);
  assert.equal(c.bodies.length,1);assert.throws(()=>G.remove(c,'bodies',1),/selection/);
});
test('duplicate boxes and unresolved overlaps refused',()=>{
  let a=G.put(source(),'bodies',actor(),size);assert.throws(()=>G.put(a,'bodies',actor(),size),/Duplicate/);
  assert.throws(()=>G.put(a,'ignore_regions',unresolved([25,25,50,50]),size),/overlap/);
  a=G.put(a,'ignore_regions',unresolved(),size);assert.throws(()=>G.put(a,'bodies',actor([65,65,82,82]),size),/overlap/);
});
test('viewport must contain every saved geometry',()=>{
  let a=G.put(source(),'bodies',actor(),size);assert.throws(()=>G.region(a,[12,0,1280,720],size),/exclude/);
  a=G.region(a,[0,0,80,90],size);assert.throws(()=>G.put(a,'bodies',actor([90,30,100,40]),size),/checked native/);
  assert.throws(()=>G.attest(a,size,true,false),/Full known/);
});
test('explicit full-frame empty required, no empty on ignored/positive',()=>{
  const a=source();assert.throws(()=>G.attest(a,size,false,true),/Empty requires/);assert.throws(()=>G.attest(a,size,true,false),/explicit empty/);
  const b=G.attest(a,size,true,true);assert.equal(G.draft(b,size).verified_empty_actor_region,true);
  assert.equal(G.put(b,'bodies',actor(),size).verified_empty_actor_region,false);
  assert.throws(()=>G.attest(G.put(a,'ignore_regions',unresolved(),size),size,true,true),/Full known/);
  assert.throws(()=>G.attest(G.put(a,'bodies',actor(),size),size,true,true),/Empty requires/);
});
test('scene changes clear assertions and non-gameplay actors refused',()=>{
  const a=G.attest(G.put(source(),'bodies',actor(),size),size,true,false),b=G.scene(a,'postgame');
  assert.equal(b.coverage,'partial_diagnostic');assert.throws(()=>G.draft(b,size),/Only gameplay/);
});
test('neutral actor requires explicit evidence and canonical fields prohibited',()=>{
  let a=actor();a.kind='visible_neutral_actor';assert.throws(()=>G.put(source(),'bodies',a,size),/evidence note/);
  a.neutral_evidence_note='visible fixture cue';const d=G.put(source(),'bodies',a,size);assert.equal(G.draft(d,size).bodies[0].neutral_evidence_note,a.neutral_evidence_note);
  assert.throws(()=>G.put(source(),'bodies',{...actor(),identity:'guess'},size),/Identity/);
});
test('strict geometry export has only receipt fields',()=>{
  let a=G.attest(G.put(source(),'bodies',actor(),size),size,true,false);a.permission=true;a.review_status='adjudicated';a.reviewer='bad';
  const d=G.draft(a,size);assert.deepEqual(Object.keys(d).sort(),['bodies','coverage','ignore_regions','review_region','scene','verified_empty_actor_region'].sort());
  assert.deepEqual(d.bodies[0],actor());
});
test('source match by original SHA and full dimensions, no ambiguous ID',()=>{
  const m={version:'tft-body-training-input/2.0',sources:[{id:'a',sha256:'ab',frame_size:size}]};
  assert.equal(G.matchSource(m,'ab',size),'a');assert.throws(()=>G.matchSource(m,'other',size),/hash/);assert.throws(()=>G.matchSource(m,'ab',[720,1280]),/dimensions/);
  m.sources.push({...m.sources[0]});assert.throws(()=>G.matchSource(m,'ab',size),/uniquely/);
  m.sources[1].sha256='other';assert.throws(()=>G.matchSource(m,'ab',size),/ambiguous/);
});
function chunk(tag,body=Buffer.alloc(0)){let header=Buffer.alloc(8);header.writeUInt32BE(body.length);header.write(tag,4);return Buffer.concat([header,body,Buffer.alloc(4)])}
function png(extra=[]){const h=Buffer.alloc(13);h.writeUInt32BE(96);h.writeUInt32BE(64,4);return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',h),...extra,chunk('IEND')])}
test('static PNG header inspection and orientation/animation refusal',()=>{
  assert.deepEqual(G.rasterHeader(png()),{mime:'image/png',size:[96,64]});
  for(const tag of ['eXIf','acTL','fcTL','fdAT'])assert.throws(()=>G.rasterHeader(png([chunk(tag)])),/orientation metadata or animation/);
  assert.throws(()=>G.rasterHeader(png().subarray(0,-1)),/Truncated|Missing/);
});
function jpeg(extra=[]){return Buffer.concat([Buffer.from([255,216,255,224,0,6,0,0,0,0]),...extra,Buffer.from([255,192,0,11,8,0,64,0,96,1,1,17,0,255,218,0,2,255,217])])}
test('JPEG native size inspection rejects metadata and trailing bytes',()=>{
  assert.deepEqual(G.rasterHeader(jpeg()),{mime:'image/jpeg',size:[96,64]});
  for(const marker of [225,226])assert.throws(()=>G.rasterHeader(jpeg([Buffer.from([255,marker,0,4,0,0])])),/metadata/);
  assert.throws(()=>G.rasterHeader(Buffer.concat([jpeg(),Buffer.from([0])])),/end at/);
});
