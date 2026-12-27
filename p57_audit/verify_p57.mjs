
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";
const BASE="http://127.0.0.1:8765/index.html";
const c=await connect();
async function st(tag){ const s=await c.ev(`(function(){var b=document.getElementById('p55DateBtn'); var ss=sessionStorage.getItem('be_p57_range_v1'); return {url:location.search, cards:document.querySelectorAll('#list .card').length, btn:b?b.innerText.trim():null, cls:b?b.className:null, saved:ss};})()`); console.log(tag, JSON.stringify(s)); return s; }
async function nav(u){ await c.nav(u); await c.waitReady(); await sleep(500); }
await c.viewport(390,844,true); await c.media("light");
await nav(BASE+"?lang=zh"); await c.ev("sessionStorage.clear(); true");
await nav(BASE+"?lang=zh&date=range&from=2026-12-28&to=2027-01-02&p57cb="+Date.now()); await st("1 filtered");
// simulate lost URL params then reload
await c.ev("history.replaceState(null,'',location.pathname+'?lang=zh'); location.reload(); true"); await sleep(2200); await c.waitReady(); await sleep(600);
let s=await st("2 after lost-url reload (expect range back)");
// reload again: nav type reload, saved still there
await c.send("Page.reload"); await sleep(2000); await c.waitReady(); await sleep(500); await st("3 after normal reload");
// clear range -> storage should be removed
await c.ev("var cr=document.getElementById('clearRange'); if(cr){cr.click();} true"); await sleep(400); await st("4 after clearRange click");
await c.ev("history.replaceState(null,'',location.pathname+'?lang=zh'); location.reload(); true"); await sleep(2200); await c.waitReady(); await sleep(500); await st("5 reload plain after clear (expect no range)");
// apply again then choose date chip today -> clears saved
await nav(BASE+"?lang=zh&date=range&from=2026-12-28&to=2027-01-02&p57cb="+Date.now()); await st("6 filtered again");
await c.ev("var ch=document.querySelector('#dateChips .chip[data-k=\"today\"]'); if(ch) ch.click(); true"); await sleep(500); await st("7 after today chip");
await c.ev("history.replaceState(null,'',location.pathname+'?lang=zh'); location.reload(); true"); await sleep(2200); await c.waitReady(); await sleep(500); await st("8 reload plain after today chip (expect no range)");
process.exit(0);
