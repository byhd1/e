import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const c=await connect(); await c.viewport(1280,1000,false); await c.media("light");
await c.nav("http://127.0.0.1:8765/index.html?lang=zh&nostats=1&_="+Date.now()); await c.waitReady(); await sleep(500);
console.log(JSON.stringify(await c.ev(`(() => { const ev=JSON.parse(document.getElementById('events-data').textContent); const seen=new Set(); const uniq=ev.filter(e=>{const k=(e.t||'').trim().toLowerCase(); if(seen.has(k)) return false; seen.add(k); return true;}); return {ev:ev.length, dedup:uniq.length, cards:document.querySelectorAll('.card').length, dayGroups:document.querySelectorAll('.day-group').length, title:document.title, hasV:!!ev.find(e=>e.id==='452196969b3e03e25257')}; })()`)));
await c.ev("(function(){var q=document.getElementById('q'); q.value='Рождеству'; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()"); await sleep(500);
console.log('search', JSON.stringify(await c.ev(`(() => { const cs=[...document.querySelectorAll('.card')]; return {n:cs.length, titles:cs.map(x=>x.querySelector('.ev-title')?.innerText||x.innerText.split('\\n')[0]), text:cs[0]?.innerText.slice(0,400)}; })()`)));
await c.shot("p51_audit/local_search_vitebsk_1280.png"); process.exit(0);

