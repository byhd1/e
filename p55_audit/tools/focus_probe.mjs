import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const c=await connect();
await c.nav("http://127.0.0.1:8765/index.html?lang=zh&_focus="+Date.now()); await sleep(1200); await c.waitReady();
console.log("before", await c.ev("document.activeElement && document.activeElement.tagName+'#'+document.activeElement.id"));
console.log("after focus", await c.ev("(function(){var b=document.getElementById('p55DateBtn'); b.focus(); return document.activeElement===b ? 'btn' : document.activeElement.tagName+'#'+document.activeElement.id;})()"));
console.log("after click", await c.ev("(function(){document.getElementById('p55DateBtn').click(); return document.activeElement.tagName+'#'+document.activeElement.id;})()"));
await sleep(200);
console.log("in modal", await c.ev("document.activeElement.tagName+'#'+document.activeElement.id"));
await c.ev("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); true");
await sleep(250);
console.log("after esc", await c.ev("document.activeElement.tagName+'#'+document.activeElement.id+' hidden='+document.getElementById('p55Overlay').hidden"));
c.ws.close(); process.exit(0);

