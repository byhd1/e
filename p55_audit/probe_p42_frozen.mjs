import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";
const c=await connect();
const inj=await c.send("Page.addScriptToEvaluateOnNewDocument",{source:"(() => { const R=Date; const F="+Date.parse("2026-12-26T19:30:00Z")+"; class D extends R { constructor(...a){ if(a.length===0) super(F); else super(...a); } static now(){ return F; } } window.Date = D; })();"});
await c.viewport(1280,1000,false); await c.nav("http://127.0.0.1:8765/index.html?lang=zh&free=1&city="+encodeURIComponent("Минск")+"&nostats=1&x="+Date.now()); await c.waitReady(); await sleep(900);
const o=await c.ev(`(function(){var d=document.getElementById('dateRange'); var det=document.querySelector('#list details.day-multi'); var g=document.querySelector('#list .day-grid'); return {now:new Date().toString(), dateVal:d?d.value:'', det:!!det, multi:document.querySelectorAll('#list .day-multi .card').length, grid:document.querySelectorAll('#list .day-grid .card').length, heads:[].map.call(document.querySelectorAll('#list .day-head'),function(x){return x.innerText.replace(/\\s+/g,' ')}), count:(document.getElementById('countLine')||{}).innerText, html:document.getElementById('list').innerText.slice(0,500)};})()`);
console.log(JSON.stringify(o,null,1));
try{await c.send("Page.removeScriptToEvaluateOnNewDocument",{identifier:inj.result.identifier});}catch(e){}
c.ws.close(); process.exit(0);

