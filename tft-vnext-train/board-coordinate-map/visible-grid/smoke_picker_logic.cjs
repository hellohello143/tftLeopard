/* Local offline click/editor logic verification; not a real browser/rendering test. */
'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm');
const crypto=require('node:crypto').webcrypto;
class Element {
  constructor(kind='div') {this.kind=kind;this.children=[];this.attrs={};this.listeners={};this.value='';this.hidden=false;}
  replaceChildren(){this.children=[];}
  append(x){this.children.push(x);}
  setAttribute(k,v){this.attrs[k]=v;}
  addEventListener(k,v){this.listeners[k]=v;}
  getContext(){return new Proxy({}, {get:(_t,k)=>k==='canvas'?this:(()=>{})});}
  getBoundingClientRect(){return {left:34,top:160,width:this.width*.736,height:this.height*.736};}
  click(){if(this.onclick)this.onclick();}
}
async function run(){
 const [raster,planFile,out]=process.argv.slice(2);
 assert(raster&&planFile&&out&&!fs.existsSync(out),'provide fresh output path and local click plan');
 const p=JSON.parse(fs.readFileSync(planFile,'utf8')), data=fs.readFileSync(raster), es={};
 const d={getElementById:(k)=>es[k]??=new Element(),createElement:(k)=>new Element(k)};
 const set=(k,v)=>{d.getElementById(k).value=String(v);};
 set('rows',4);set('mode','fit');set('side','near_bench');set('slot',0);
 set('left',0);set('top',0);set('right',0);set('bottom',0);set('parity',0);
 const blobs={};
 const context=vm.createContext({document:d,crypto,Uint8Array,Blob,
     URL:{createObjectURL:(q)=>{blobs.export=q;return 'blob:local';},revokeObjectURL:()=>{}},
     setTimeout:(fn)=>fn(),createImageBitmap:async()=>({width:p.frame_size[0],height:p.frame_size[1],close:()=>{}})});
 const html=fs.readFileSync(require('node:path').join(__dirname,'calibrate_clicks.html'),'utf8');
 vm.runInContext(/<script>([\s\S]+)<\/script>/.exec(html)[1],context);
 await es.image.onchange({target:{files:[{arrayBuffer:async()=>data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength)}]}});
 assert(es.source.textContent.includes(p.source_sha256));
 for(let i=0;i<4;i++){const k=['left','top','right','bottom'][i];set(k,p.viewport_xyxy_px[i]);es[k].onchange();}
 set('rows',p.board.rows);es.rows.onchange();
 set('parity',p.board.shifted_parity);es.parity.onchange();
 const click=(x,y)=>{
   const r=es.canvas.getBoundingClientRect();
   es.canvas.listeners.click({clientX:r.left+x*r.width/es.canvas.width,clientY:r.top+y*r.height/es.canvas.height});
 };
 for(const a of p.board.anchors){
   set('mode',a.role);es.mode.onchange();
   const tag=a.row+':'+a.col;
   const btn=es.grid.children.flatMap(x=>x.children).find(q=>q.textContent===tag);
   assert(btn,'missing cell button '+tag);
   btn.click();click(...a.px);
 }
 if(p.bench_slots?.length){
   const z=p.bench_slots[0];
   set('mode','bench');es.mode.onchange();set('side',z.region);es.side.onchange();set('slot',z.screen_slot);es.slot.onchange();
   for(const xy of z.polygon_px)click(...xy);
 }
 assert.equal(es.save.disabled,false);
 es.save.click();
 assert(blobs.export);
 const profile=JSON.parse(await blobs.export.text());
 assert.equal(profile.source_sha256,p.source_sha256);
 assert.equal(profile.board.anchors.length,p.board.anchors.length);
 assert(profile.board.anchors.every(a=>['fit','check'].includes(a.role)));
 assert.equal(profile.owner_alignment,'unknown');
 fs.writeFileSync(out,JSON.stringify(profile,null,2)+'\n',{flag:'wx',mode:0o600});
 console.log("Click-editor JS passed with browser API shim; expected local SHA, selected cells, bench polygon and export.")
}
run().catch(e=>{console.error(e);process.exitCode=1;});
