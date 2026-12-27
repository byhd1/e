import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";
import fs from "node:fs";
fs.mkdirSync("p60_audit/shots", { recursive: true });
const c = await connect();
await c.viewport(1280, 1000, false);
await c.media("light");
const out = {};
const snap = () => c.ev(`(function(){
  var E=JSON.parse(document.getElementById('events-data').textContent);
  var groups=[...document.querySelectorAll('#list .day-group')].map(function(g){
    return {date:g.getAttribute('data-date')||'', head:((g.querySelector('.day-head')||{}).innerText||'').replace(/\s+/g,' ').trim(),
      cards:[...g.querySelectorAll('.card')].map(function(x){return {id:x.getAttribute('data-id')||'', title:((x.querySelector('.card-title')||{}).innerText||'').trim(), cls:x.className};})};
  });
  var dm=document.querySelector('#list .day-multi');
  var dmCards=dm?[...dm.querySelectorAll('.card')].map(function(x){return {id:x.getAttribute('data-id')||'', title:((x.querySelector('.card-title')||{}).innerText||'').trim()};}):[];
  var snow=E.filter(function(e){return (e.t||'').indexOf('Снежное шоу')>=0||(e.t||'').indexOf('Снежное')>=0;}).map(function(e){return {id:e.id,t:e.t,d:e.d,sd:e.sd,e:e.e,tm:e.tm,u:e.u};});
  return {ev:E.length, hero:[...document.querySelectorAll('.hero-stats b')].map(function(b){return b.textContent.trim();}),
    cards:document.querySelectorAll('#list .card').length,
    groups:groups, multi:dm?{open:dm.hasAttribute('open'), count:((dm.querySelector('.de-count')||{}).innerText||'').trim(), titles:dmCards}:null,
    snow:snow, countLine:((document.getElementById('countLine')||{}).innerText||'').replace(/\s+/g,' ').trim(),
    bodyW:document.documentElement.scrollWidth, iw:innerWidth, errs:(window.__errs||[]).slice(-5)};
})()`);
async function search(q){
  await c.ev(`(function(){var i=document.getElementById('q'); i.value=${JSON.stringify(q)}; i.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(600);
  return await snap();
}
await c.nav("http://127.0.0.1:8765/?lang=zh", 1800); await sleep(600);
out.home = await snap();
await c.shot("p60_audit/shots/p60_zh_home_1280.png");
out.searchSnow = await search("Снежное шоу");
await c.shot("p60_audit/shots/p60_zh_search_snow_1280.png");
out.searchDinamo = await search("Динамо");
out.searchSvet = await search("Светомузыкальная");
out.searchPark = await search("Парк Мира");
out.search21807 = await search("Верхнем городе");
// 12-28..12-29 range filter should still include long event via multi-day logic
await c.nav("http://127.0.0.1:8765/?lang=zh&date=range&from=2026-12-28&to=2026-12-29", 1800); await sleep(500);
out.range2829 = await snap();
await c.nav("http://127.0.0.1:8765/?lang=en", 1800); await sleep(500);
out.en = await snap();
await c.shot("p60_audit/shots/p60_en_home_1280.png");
await c.media("dark"); await c.nav("http://127.0.0.1:8765/?lang=zh", 1800); await sleep(500);
out.dark = await snap();
await c.shot("p60_audit/shots/p60_zh_home_dark_1280.png");
await c.media("light");
await c.viewport(390, 844, true);
await c.nav("http://127.0.0.1:8765/?lang=zh", 1800); await sleep(600);
out.m390 = await snap();
await c.shot("p60_audit/shots/p60_zh_home_390.png");
out.m390search = await search("Снежное шоу");
await c.shot("p60_audit/shots/p60_zh_search_snow_390.png");
fs.writeFileSync("p60_audit/probe.json", JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
c.close && c.close();
