import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";
const c = await connect();
await c.viewport(1280, 1000, false); await c.media("light");
await c.nav("http://127.0.0.1:8765/?lang=zh"); await c.waitReady(); await sleep(500);
const r = await c.ev(`(function(){
  var all=EV.length, f={}, cats={}, cities={};
  EV.forEach(function(e){var k=e.f===1||e.f===true?'1':(e.f===0||e.f===false?'0':'null'); f[k]=(f[k]||0)+1; cats[e.cat]=(cats[e.cat]||0)+1; if(e.c){cities[e.c]=(cities[e.c]||0)+1;}});
  var dm=document.querySelector('#list .day-multi'); return {all:all, f:f, cards:document.querySelectorAll('#list .card').length, groups:document.querySelectorAll('.day-group').length, multi:dm?dm.querySelectorAll('.card').length:0, cats:cats, cities:cities, title:document.title};
})()`);
console.log(JSON.stringify(r)); c.close && c.close(); process.exit(0);
