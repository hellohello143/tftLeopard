/* Pure state and native-coordinate logic for offline body geometry drafts. */
(function(root,factory) {
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.BodyGeometry=api;
})(globalThis,function() {
  'use strict';
  const require=(ok,msg)=>{if(!ok)throw Error(msg)};
  const copy=x=>JSON.parse(JSON.stringify(x));
  const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
  const inside=(a,b)=>a[0]<=b[0]&&a[1]<=b[1]&&a[2]>=b[2]&&a[3]>=b[3];
  const intersects=(a,b)=> Math.min(a[2],b[2])>Math.max(a[0],b[0])&&Math.min(a[3],b[3])>Math.max(a[1],b[1]);
  const full=size=>[0,0,...size];
  const box=(b,size)=>Array.isArray(b)&&b.length===4&&b.every(Number.isInteger)&&b[0]>=0&&b[1]>=0&&b[2]<=size[0]&&b[3]<=size[1]&&b[0]<b[2]&&b[1]<b[3];
  const make=size=>{
    require(Array.isArray(size)&&size.length===2&&size.every(v=>Number.isInteger(v)&&v>0)&&size[0]*size[1]<=16777216,'Unsupported native raster');
    return {scene:'unknown',coverage:'partial_diagnostic',review_region:full(size),verified_empty_actor_region:false,bodies:[],ignore_regions:[]};
  };
  function point(x,y,rect,size) {
    require([x,y,rect.left,rect.top,rect.width,rect.height].every(Number.isFinite)&&rect.width>0&&rect.height>0,'Invalid displayed canvas');
    return [Math.min(size[0],Math.max(0,(x-rect.left)*size[0]/rect.width)),Math.min(size[1],Math.max(0,(y-rect.top)*size[1]/rect.height))];
  }
  function snap(v){let r=Math.round(v);return Math.abs(v-r)<1e-7?r:v}
  function drag(a,b,size) {
    if(Math.abs(a[0]-b[0])<1e-7||Math.abs(a[1]-b[1])<1e-7)return null;
    let out=[Math.floor(snap(Math.min(a[0],b[0]))),Math.floor(snap(Math.min(a[1],b[1]))),Math.ceil(snap(Math.max(a[0],b[0]))),Math.ceil(snap(Math.max(a[1],b[1])))];
    return box(out,size)?out:null;
  }
  function resetClaims(d){d.coverage='partial_diagnostic';d.verified_empty_actor_region=false;return d}
  function validateItem(category,z,size,roi) {
    require(box(z.bbox_xyxy_px,size)&&inside(roi,z.bbox_xyxy_px),'Rectangle must be within checked native region');
    if(category==='bodies') {
      require(['visible_actor','visible_neutral_actor'].includes(z.kind),'Choose actor kind');
      require(['clear','partial_visible'].includes(z.visibility),'Choose visibility');
      require(['field','bench','unknown'].includes(z.zone_hint),'Choose zone');
      if(z.kind==='visible_neutral_actor')require(typeof z.neutral_evidence_note==='string'&&z.neutral_evidence_note.trim(),'Neutral actors require observed evidence note');
      require(!('identity'in z)&&!('owner'in z)&&!('cell'in z),'Identity is not a body label');
    }else require(category==='ignore_regions'&&['occluded','ambiguous_actor','overlay','unreviewable'].includes(z.reason),'Choose ignore reason');
  }
  function put(d,category,z,size,index=null) {
    require(category==='bodies'||category==='ignore_regions','Invalid annotation category');
    validateItem(category,z,size,d.review_region);
    const n=copy(d),list=n[category];
    require(index===null||(Number.isInteger(index)&&index>=0&&index<list.length),'Invalid selection');
    require(!list.some((v,i)=>i!==index&&equal(v.bbox_xyxy_px,z.bbox_xyxy_px)),'Duplicate rectangle');
    const other=category==='bodies'?'ignore_regions':'bodies';
    require(!n[other].some(v=>intersects(v.bbox_xyxy_px,z.bbox_xyxy_px)),'Actor cannot overlap an unresolved region');
    if(index===null)list.push(copy(z));else list[index]=copy(z);
    return resetClaims(n);
  }
  function remove(d,category,index) {
    require(['bodies','ignore_regions'].includes(category)&&Number.isInteger(index)&&index>=0&&index<d[category].length,'Invalid selection');
    const n=copy(d);n[category].splice(index,1);return resetClaims(n);
  }
  function region(d,b,size) {
    require(box(b,size),'Invalid review region');
    require([...d.bodies,...d.ignore_regions].every(z=>inside(b,z.bbox_xyxy_px)),'Region would exclude existing annotations');
    const n=copy(d);n.review_region=b.slice();return resetClaims(n);
  }
  function scene(d,value) {
    require(['unknown','gameplay','postgame','carousel','other'].includes(value),'Unsupported scene');
    const n=copy(d);n.scene=value;return resetClaims(n);
  }
  function attest(d,size,exhaustive,empty) {
    const n=copy(d);
    require(typeof exhaustive==='boolean'&&typeof empty==='boolean','Explicit coverage and empty flags required');
    if(exhaustive)require(n.scene!=='unknown'&&equal(n.review_region,full(size))&&!n.ignore_regions.length,'Full known scene and no ignored area required');
    if(empty)require(exhaustive&&!n.bodies.length&&!n.ignore_regions.length,'Empty requires exhaustive reviewed frame with no boxes');
    require(!(exhaustive&&!n.bodies.length&&!empty),'Exhaustive frame with zero actors requires explicit empty confirmation');
    n.coverage=exhaustive?'exhaustive_visible':'partial_diagnostic';n.verified_empty_actor_region=empty;
    return n;
  }
  function draft(d,size) {
    require(['gameplay','postgame','carousel','other'].includes(d.scene),'Choose actual observed scene before exporting');
    require(d.scene==='gameplay'||!d.bodies.length,'Only gameplay scene may contain visible actor boxes');
    require(box(d.review_region,size),'Invalid checked rectangle');
    for(const c of ['bodies','ignore_regions'])for(const [i,z]of d[c].entries()){
      validateItem(c,z,size,d.review_region);
      require(!d[c].slice(0,i).some(q=>equal(q.bbox_xyxy_px,z.bbox_xyxy_px)),'Duplicate rectangle');
    }
    require(!d.bodies.some(x=>d.ignore_regions.some(y=>intersects(x.bbox_xyxy_px,y.bbox_xyxy_px))),'Actor overlaps unresolved region');
    require(['exhaustive_visible','partial_diagnostic'].includes(d.coverage),'Unknown coverage');
    attest(d,size,d.coverage==='exhaustive_visible',d.verified_empty_actor_region);
    return {scene:d.scene,coverage:d.coverage,review_region:d.review_region.slice(),verified_empty_actor_region:d.verified_empty_actor_region,
      bodies:d.bodies.map(z=>({bbox_xyxy_px:z.bbox_xyxy_px.slice(),kind:z.kind,visibility:z.visibility,zone_hint:z.zone_hint,...(z.kind==='visible_neutral_actor'?{neutral_evidence_note:z.neutral_evidence_note.trim()}:{})})),
      ignore_regions:d.ignore_regions.map(z=>({bbox_xyxy_px:z.bbox_xyxy_px.slice(),reason:z.reason}))};
  }
  // Conservative encoded-raster inspection. Accept static PNG (no eXIf/animation) or
  // JPEG without APP1/APP2 metadata. Refuse rotated or ambiguously oriented source.
  function rasterHeader(bytes) {
    require(bytes instanceof Uint8Array&&bytes.length>=24&&bytes.length<=64*1024*1024,'Unsupported source byte length');
    const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
    if(equal([...bytes.slice(0,8)],[137,80,78,71,13,10,26,10])){
      let p=8,w=0,h=0,first=true,ended=false;
      while(p+12<=bytes.length) {
        const n=v.getUint32(p),tag=String.fromCharCode(...bytes.slice(p+4,p+8));
        require(p+n+12<=bytes.length,'Truncated PNG chunk');
        require(!['eXIf','acTL','fcTL','fdAT'].includes(tag),'PNG has orientation metadata or animation; use a native unrotated still');
        if(first){require(tag==='IHDR'&&n===13,'Invalid PNG header');w=v.getUint32(p+8);h=v.getUint32(p+12);first=false}
        if(tag==='IEND'){require(n===0&&p+12===bytes.length,'Unexpected trailing PNG data');ended=true;break}
        p+=n+12;
      }
      require(ended,'Missing PNG end');make([w,h]);return {mime:'image/png',size:[w,h]};
    }
    require(bytes[0]===255&&bytes[1]===216,'Use a static native PNG or JPEG');
    // Conservative full-byte screen catches metadata after the first compressed scan too.
    for(let i=2;i+1<bytes.length;i++)require(!(bytes[i]===255&&[225,226].includes(bytes[i+1])),'JPEG may contain EXIF/XMP/ICC or multiple-image metadata; use a native metadata-free still');
    require(bytes[bytes.length-2]===255&&bytes[bytes.length-1]===217,'JPEG must end at one complete image');
    let p=2,w=0,h=0,seen=false;
    while(p+4<=bytes.length){
      require(bytes[p++]===255,'Invalid JPEG segment');
      while(p<bytes.length&&bytes[p]===255)p++;
      let marker=bytes[p++];
      if(marker===0xda){seen=true;break}
      require(![0xd9,0xd8,0x01].includes(marker)&&!(marker>=0xd0&&marker<=0xd7),'Unexpected JPEG marker');
      require(p+2<=bytes.length,'Truncated JPEG segment');let len=v.getUint16(p);
      require(len>=2&&p+len<=bytes.length,'Truncated JPEG segment');
      require(marker!==0xe1&&marker!==0xe2,'JPEG has EXIF/XMP/ICC or multiple-image metadata; use a native metadata-free still');
      if([0xc0,0xc1,0xc2].includes(marker)){require(len>=8&&!w&&!h,'Invalid JPEG frame');h=v.getUint16(p+3);w=v.getUint16(p+5)}
      p+=len;
    }
    require(seen&&w>0&&h>0,'JPEG has no supported image frame');make([w,h]);return {mime:'image/jpeg',size:[w,h]};
  }
  function matchSource(manifest,sha,size) {
    require(manifest?.version==='tft-body-training-input/2.0'&&Array.isArray(manifest.sources),'Select body v2 intake manifest');
    const rows=manifest.sources.filter(v=>v.sha256===sha);
    require(rows.length===1,'Exact source hash does not uniquely match intake');
    const row=rows[0];
    require(typeof row.id==='string'&&row.id.trim()&&manifest.sources.filter(q=>q.id===row.id).length===1,'Source ID missing or ambiguous');
    require(Array.isArray(row.frame_size)&&equal(row.frame_size,size),'Native raster dimensions disagree with intake');
    return row.id;
  }
  return {copy,equal,make,point,drag,box,put,remove,region,scene,attest,draft,rasterHeader,matchSource};
});
