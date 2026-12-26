import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const BASE = "http://127.0.0.1:8765/index.html";
const c = await connect();
await c.viewport(1280, 1000, false);
await c.nav(BASE + "?lang=zh&_=" + Date.now());
await sleep(800); await c.waitReady(); await sleep(300);
const r = await c.ev(`(function(){
  var hero=[].slice.call(document.querySelectorAll('.hero-stats .stat b')).map(function(x){return x.innerText});
  var cards=document.querySelectorAll('#list .card').length;
  var dhs=[].slice.call(document.querySelectorAll('#list .day-head')).map(function(x){return x.innerText.replace(/\\s+/g,' ').trim()});
  var count=document.getElementById('countLine')?document.getElementById('countLine').innerText:'';
  var ev=JSON.parse(document.getElementById('events-data').textContent);
  var target=ev.filter(function(e){return e.id==='c99a95899508eea74536'||e.id==='b3d20f2d208962d10156'||e.id==='2d7d46c8b1baf906ad80'});
  return {hero:hero, cards:cards, dayHeads:dhs.slice(0,3), countLine:count, raw:ev.length,
    targets:target.map(function(e){return {id:e.id,d:e.d,t:e.t,tm:e.tm,fs:e.fs,free:e.f,zh:e.tl&&e.tl.zh,ds:e.ds.slice(0,80)}})};
})()`);
console.log(JSON.stringify(r, null, 1));
// filter free/city counts
await c.ev(`(function(){ localStorage.clear(); })()`);
const res = await c.ev(`(async function(){
  function cnt(){return {count:document.getElementById('countLine').innerText, cards:document.querySelectorAll('#list .card').length,
    free:document.querySelectorAll('.quick-chip[data-quick="free"]').length, filterTxt:document.getElementById('filterToggle').innerText};
  }
  return cnt();
})()`);
console.log('init', JSON.stringify(res));
await c.close();
