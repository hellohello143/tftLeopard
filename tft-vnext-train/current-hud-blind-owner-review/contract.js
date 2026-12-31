'use strict';
const HudContract=Object.freeze({
  typed(field,raw){
    if(typeof raw!=='string')throw Error('Exact literal required');
    if(field==='phase.round_raw'){
      if(!/^[1-9]-[1-9]$/.test(raw))throw Error('Enter exact round token, e.g. 3-2');
      return raw;
    }
    if(!['lobby.level','economy.gold'].includes(field)||!/^[0-9]{1,4}$/.test(raw))throw Error('Enter exact visible digit token');
    const v=Number(raw);if(field==='lobby.level'&&(v<1||v>11))throw Error('Level outside source contract');
    return v;
  },
  box(b,w,h){
    return Array.isArray(b)&&b.length===4&&b.every(Number.isInteger)&&0<=b[0]&&b[0]<b[2]&&b[2]<=w&&0<=b[1]&&b[1]<b[3]&&b[3]<=h;
  },
  drag(a,b,w,h){
    const clamp=(z,n)=>Math.min(n,Math.max(0,z));
    const out=[clamp(Math.floor(Math.min(a[0],b[0])),w),clamp(Math.floor(Math.min(a[1],b[1])),h),
      clamp(Math.ceil(Math.max(a[0],b[0])),w),clamp(Math.ceil(Math.max(a[1],b[1])),h)];
    return this.box(out,w,h)?out:null;
  },
  nonReadable(status,reason){
    if(!['hidden','occluded','unreadable','ambiguous','not_applicable'].includes(status))throw Error('Choose a reviewed state');
    if(typeof reason!=='string'||!reason.trim()||reason.length>300)throw Error('Give a concise reason');
    return {status,raw_literal:null,value:null,roi_xyxy:null,reason};
  }
});
if(typeof module!=='undefined')module.exports=HudContract;
