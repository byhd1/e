import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const c=await connect();
await c.viewport(1280,1000,false); await c.media("light");
await c.nav("http://127.0.0.1:8765/index.html?lang=zh&nostats=1&_="+Date.now()); await c.waitReady(); await sleep(500);
console.log(JSON.stringify(await c.ev("(() => ({cards:document.querySelectorAll('#list .card').length, total:(document.getElementById('heroStats')?.innerText||document.body.innerText).slice(0,0), stats:[...document.querySelectorAll('.hero-stats b')].map(b=>b.textContent), days:document.querySelectorAll('#list .day-head').length, ok:window.__p1Ready}))()")));
await c.ev("(function(){var i=document.getElementById('q'); i.value='Гомель'; i.dispatchEvent(new Event('input',{bubbles:true})); return true;})()"); await sleep(350);
console.log('gomel search',JSON.stringify(await c.ev("(() => ({cards:document.querySelectorAll('#list .card').length,t:[...document.querySelectorAll('#list .card .ev-title')].map(x=>x.innerText).slice(0,8), meta:document.querySelector('.list-meta')?.innerText}))()")));
// clear and test one extra link/title
const url="http://127.0.0.1:8765/index.html?lang=zh&nostats=1&q="+encodeURIComponent("Танцуют все");
await c.nav(url); await c.waitReady(); await sleep(400);
console.log('search1',JSON.stringify(await c.ev("(() => ({cards:document.querySelectorAll('#list .card').length,text:document.querySelector('#list')?.innerText.slice(0,700)}))()")));
await c.shot("p52_audit/shots/p52_local_gomel_search_1280.png");
console.log('errs',JSON.stringify(c.errs)); process.exit(0);
