import { connect } from "../../p32_audit/tools/cdp_lib.mjs";
const c=await connect();
await c.viewport(1280,1000,false);
await c.nav("http://127.0.0.1:8765/index.html?lang=zh&nostats=1&free=1&city="+encodeURIComponent("Минск")+"&dbg="+Date.now());
await c.waitReady(); await new Promise(r=>setTimeout(r,600));
console.log(JSON.stringify(await c.ev("(function(){var dg=document.querySelector('#list .day-group');var g=Array.from(document.querySelectorAll('#list .day-group')).map(function(d){return {date:d.getAttribute('data-date'),html:d.outerHTML.slice(0,500)};});return {today:window.__TODAY_ISO||null, now:window.__p8Now||null, dg:g.slice(0,2), cards:document.querySelectorAll('#list .card').length};})()"),null,1));
process.exit(0);
