import { connect } from "../../p32_audit/tools/cdp_lib.mjs";
const c=await connect();
await c.viewport(1280,1000,false);
await c.nav("http://127.0.0.1:8765/index.html?lang=zh&nostats=1&cat=festival&dbg="+Date.now());
await c.waitReady(); await new Promise(r=>setTimeout(r,600));
console.log(JSON.stringify(await c.ev("(function(){var dg=document.querySelector('#list .day-group');var d=dg?dg.querySelector('details.day-multi'):null;return {cards:document.querySelectorAll('#list .card').length,date:dg?dg.getAttribute('data-date'):null, head:dg?dg.innerText.replace(/\\s+/g,' ').slice(0,130):'', dm:document.querySelectorAll('#list details.day-multi').length, open:d?d.open:null,n:d?d.querySelectorAll('.card').length:0,grid:dg?dg.querySelectorAll(':scope > .grid > .card').length:null, multiQ:location.search};})()")));
process.exit(0);
