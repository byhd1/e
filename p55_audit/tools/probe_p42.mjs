import { connect } from "../../p32_audit/tools/cdp_lib.mjs";
const c=await connect();
await c.viewport(1280,1000,false);
await c.nav("http://127.0.0.1:8765/index.html?lang=zh&nostats=1&free=1&city="+encodeURIComponent("Минск")+"&dbg="+Date.now());
await c.waitReady();
await new Promise(r=>setTimeout(r,700));
console.log(await c.ev("(function(){var dg=document.querySelector('#list .day-group');var d=dg?dg.querySelector('details.day-multi'):null;return {cards:document.querySelectorAll('#list .card').length, dg:document.querySelectorAll('#list .day-group').length, dm:document.querySelectorAll('#list details.day-multi').length, head: dg?dg.innerText.replace(/\\s+/g,' ').slice(0,400):'', ids:Array.from(document.querySelectorAll('#list .card')).slice(0,20).map(x=>x.getAttribute('data-id'))};})()"));
await c.close();

