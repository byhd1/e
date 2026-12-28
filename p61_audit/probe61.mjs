import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";
const c=await connect();
await c.viewport(1280,1000,false); await c.media("light");
await c.nav("http://127.0.0.1:8765/index.html?_="+Date.now()); await sleep(900); await c.waitReady(); await sleep(300);
const s=await c.ev(`(function(){
var E=JSON.parse(document.getElementById('events-data').textContent||'[]');
var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(b){return b.textContent.trim();});
var dm=document.querySelector('#list .day-multi');
var cards=[].map.call(document.querySelectorAll('#list .card'),function(x){return x.getAttribute('data-id')||'';});
return {ev:E.length,hero:hs,cards:cards.length,multi: dm?{open:dm.hasAttribute('open'),count:(dm.querySelector('.de-count')||{}).innerText.trim(),n:dm.querySelectorAll('.card').length,ids:[].map.call(dm.querySelectorAll('.card'),x=>x.getAttribute('data-id'))}:null,countLine:document.getElementById('countLine').innerText.replace(/\\s+/g,' ').trim()};
})()`);
console.log(JSON.stringify(s));
async function search(t){ return await c.ev(`(function(){var q=document.getElementById('q');q.value=${JSON.stringify(t)};q.dispatchEvent(new Event('input',{bubbles:true}));return true})()`) && await sleep(700) && await c.ev(`(function(){var dm=document.querySelector('#list .day-multi');var cs=[].map.call(document.querySelectorAll('#list .card'),x=>({id:x.getAttribute('data-id'),t:(x.querySelector('.card-title')||{}).textContent||'', on:!!x.closest('.day-multi'), past:x.classList.contains('is-past')}));return {n:cs.length,multi:dm?{open:dm.hasAttribute('open'),n:dm.querySelectorAll('.card').length}:null,cs:cs.slice(0,8)}})()`); }
for(const t of ['Снежное шоу','Динамо','Светомузыкальная','Волшебный граммофон','Колядки','Красный Берег']){console.log(t,JSON.stringify(await search(t)));}
process.exit(0);

