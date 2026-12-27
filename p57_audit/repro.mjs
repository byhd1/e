
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";
const BASE="http://127.0.0.1:8765/index.html";
const c=await connect();
function q(sel){return `document.querySelector(${JSON.stringify(sel)})`;}
async function snap(tag){
  const s=await c.ev(`(function(){
    var q=document.querySelector('#q'); var b=document.getElementById('p55DateBtn');
    var cards=document.querySelectorAll('#list .card').length;
    var ov=document.getElementById('evOverlay'); var p55=document.getElementById('p55Overlay');
    return {url:location.href, cards:cards, btn:b?b.innerText.trim():null, range:b?b.className:null,
      summary:(document.getElementById('filterSummary')||{}).innerText||'', count:(document.getElementById('countLine')||document.getElementById('listMeta')||{}).innerText||'',
      evOpen:!!(ov&&!ov.hidden), evTitle:(document.getElementById('evTitle')||{}).innerText||'', p55Open:!!(p55&&!p55.hidden), scrollY:window.scrollY};
  })()`);
  console.log(tag, JSON.stringify(s)); return s;
}
async function load(u){ await c.nav(u); await c.waitReady(); await sleep(500); }
await c.viewport(390,844,true); await c.media("light");
await load(BASE+"?lang=zh");
await c.ev("localStorage.clear(); sessionStorage.clear(); true");
await load(BASE+"?lang=zh&date=range&from=2026-12-28&to=2027-01-02");
let a=await snap("A initial filtered");
// open first card modal, then navigate to source link in same tab, then back
await c.ev(`(function(){var x=document.querySelector('#list .card'); x && x.click(); return !!x;})()`);
await sleep(500);
let b=await snap("B modal open");
let href=await c.ev(`(function(){var x=document.querySelector('#evOverlay .ev-btn.primary'); return x?x.href:'';})()`);
console.log("source href", href);
if(href){ await c.nav(href); await sleep(400); console.log("C external url", await c.ev("location.href")); await c.ev("history.back()"); await sleep(1500); await c.waitReady(); await sleep(500); await snap("D after back from source"); }
// now try clicking card title link (event deep link) and back
// first go to clean filtered URL
await load(BASE+"?lang=zh&date=range&from=2026-12-28&to=2027-01-02");
let h2=await c.ev(`(function(){var x=document.querySelector('#list .card-title'); return x?x.href:'';})()`);
console.log("title href", h2);
if(h2){ await c.nav(h2); await sleep(700); await c.waitReady(); await sleep(500); await snap("E event deep link page"); await c.ev("history.back()"); await sleep(1500); await c.waitReady(); await sleep(500); await snap("F after back from event link"); }
// maybe forward after back then click source link again? skip
process.exit(0);
