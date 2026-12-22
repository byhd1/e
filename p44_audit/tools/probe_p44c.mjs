import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const c = await connect();
const OUT = "p44_audit/shots";
const base = "http://127.0.0.1:8765/index.html";
const log = (...a) => console.log(...a);
const SEED = { v: 1, active: "t1", trips: [{
  id: "t1", title: "P44 测试行程", created: "2026-12-22", budget: 1200,
  expenses: [
    { id: "e1", amt: 1000, cat: "stay", note: "两晚住宿", d: "2026-12-22", at: 1797891739001 },
    { id: "e2", amt: 250.5, cat: "food", note: "咖啡馆午餐", d: "2026-12-22", at: 1797891739002 }
  ],
  days: { "2026-12-22": { city: "Минск", lodging: "", notes: "", items: [] } }
}] };
async function fresh(extra) {
  await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(400);
  await c.ev("localStorage.setItem('be_trips_v1', " + JSON.stringify(JSON.stringify(SEED)) + "); localStorage.setItem('be_p44_float_v1','1'); localStorage.setItem('be_p44_pwa_v1','1'); true");
  await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now() + (extra || "")); await c.waitReady(); await sleep(550);
}
await c.viewport(390, 844, true); await c.media("light");
await fresh();
log("home float state", JSON.stringify(await c.ev(`(() => { const f=document.getElementById('p44Float'); const r=f.getBoundingClientRect(); const tt=document.getElementById('toTop'); const tr=tt?tt.getBoundingClientRect():null; return {disp:getComputedStyle(f).display, r:{t:Math.round(r.top),h:Math.round(r.height),w:Math.round(r.width)}, text:f.innerText.replace(/\\s+/g,' ').trim(), toastBottom:getComputedStyle(document.documentElement).getPropertyValue('--x'), docH:document.documentElement.scrollHeight, docW:document.documentElement.scrollWidth, toTop:tr?{t:Math.round(tr.top),b:Math.round(tr.bottom),disp:getComputedStyle(tt).display}:null, entry:!!document.getElementById('p44Entry')}; })()`)));
await c.shot(OUT + "/p44c_390_home_float.png");
// scroll near bottom to check toTop conflict
await c.ev("window.scrollTo(0, document.documentElement.scrollHeight - innerHeight - 50); true"); await sleep(350);
log("home bottom", JSON.stringify(await c.ev(`(() => { const f=document.getElementById('p44Float').getBoundingClientRect(); const tt=document.getElementById('toTop'); const tr=tt?tt.getBoundingClientRect():null; return {toTop:tr?{t:Math.round(tr.top),b:Math.round(tr.bottom),l:Math.round(tr.left),r:Math.round(tr.right),disp:getComputedStyle(tt).display}:null, float:{t:Math.round(f.top),b:Math.round(f.bottom),l:Math.round(f.left),r:Math.round(f.right)}}; })()`)));
await c.shot(OUT + "/p44c_390_home_bottom_float.png");
// trip > budget > entry > guide
await c.ev("document.getElementById('tabTripBtn').click(); true"); await sleep(300);
await c.ev("document.getElementById('tripBudgetTab').click(); true"); await sleep(350);
await c.ev("document.getElementById('p44EntryBtn').click(); true"); await sleep(350);
log("modal state", JSON.stringify(await c.ev("({prompt:!!p44.installPrompt, guideHidden:document.getElementById('p44Guide').hidden, undoHidden:document.getElementById('p44Undo').hidden, btn:document.getElementById('p44HomeBtn').innerText, sw:document.getElementById('p44FloatToggle').getAttribute('aria-checked'), dialogH:Math.round(document.getElementById('p44Dialog').getBoundingClientRect().height), scrollH:document.getElementById('p44Dialog').scrollHeight, clientH:document.getElementById('p44Dialog').clientHeight})")));
await c.ev("p44.installPrompt = null; true");
await c.ev("document.getElementById('p44HomeBtn').click(); true"); await sleep(300);
log("guide after reset", JSON.stringify(await c.ev("({guideHidden:document.getElementById('p44Guide').hidden, guide:document.getElementById('p44Guide').innerText.replace(/\\s+/g,' ').trim().slice(0,240), url:location.search, active:document.activeElement.id, dialogH:Math.round(document.getElementById('p44Dialog').getBoundingClientRect().height)})")));
await c.shot(OUT + "/p44c_390_guide.png");
await c.ev("document.getElementById('p44GuideDone').click(); true"); await sleep(300);
log("after guide done", JSON.stringify(await c.ev("({pwa:localStorage.getItem('be_p44_pwa_v1'), guideHidden:document.getElementById('p44Guide').hidden, btn:document.getElementById('p44HomeBtn').innerText, undoHidden:document.getElementById('p44Undo').hidden})")));
// escape closes
await c.ev("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); true"); await sleep(300);
log("after esc", JSON.stringify(await c.ev("({modalHidden:document.getElementById('p44Modal').hidden, body:document.body.className, active:document.activeElement.id})")));
// open again, backdrop click closes
await c.ev("document.getElementById('p44EntryBtn').click(); true"); await sleep(300);
await c.ev("document.getElementById('p44Modal').click(); true"); await sleep(300);
log("after backdrop", JSON.stringify(await c.ev("({modalHidden:document.getElementById('p44Modal').hidden, body:document.body.className})")));
// dark
await c.media("dark"); await sleep(350);
log("dark float", JSON.stringify(await c.ev(`(() => { const f=document.getElementById('p44Float'); const cs=getComputedStyle(f); const b=f.querySelector('.p44-float-add'); const e=document.getElementById('p44Entry'); return {fBg:cs.backgroundImage.slice(0,90), fColor:cs.color, btnBg:getComputedStyle(b).backgroundColor, btnColor:getComputedStyle(b).color, entryBg:getComputedStyle(e).backgroundImage.slice(0,80), docW:document.documentElement.scrollWidth}; })()`)));
await c.ev("window.scrollTo(0, 0); document.getElementById('tabTripBtn').click(); true"); await sleep(300);
await c.shot(OUT + "/p44c_390_dark_trip.png");
await c.ev("document.getElementById('tripBudgetTab').click(); true"); await sleep(300);
await c.shot(OUT + "/p44c_390_dark_budget_float.png");
await c.ev("document.getElementById('p44EntryBtn').click(); true"); await sleep(350);
await c.shot(OUT + "/p44c_390_dark_modal.png");
await c.ev("document.getElementById('p44Close').click(); true"); await sleep(200);
await c.media("light");
// AR RTL
await c.nav(base + "?lang=ar&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(500);
await c.ev("document.getElementById('tabTripBtn').click(); true"); await sleep(250);
await c.ev("document.getElementById('tripBudgetTab').click(); true"); await sleep(300);
log("ar state", JSON.stringify(await c.ev(`(() => { const f=document.getElementById('p44Float'); const r=f.getBoundingClientRect(); const e=document.getElementById('p44Entry'); const er=e.getBoundingClientRect(); return {floatDisp:getComputedStyle(f).display, fr:{t:Math.round(r.top),l:Math.round(r.left),w:Math.round(r.width)}, ftext:f.innerText.replace(/\\s+/g,' ').trim(), entry:{t:Math.round(er.top),h:Math.round(er.height)}, etext:e.innerText.replace(/\\s+/g,' ').trim(), docW:document.documentElement.scrollWidth, iw:innerWidth}; })()`)));
await c.shot(OUT + "/p44c_390_ar_budget.png");
await c.ev("document.getElementById('p44EntryBtn').click(); true"); await sleep(350);
await c.shot(OUT + "/p44c_390_ar_modal.png");
log("ar modal", JSON.stringify(await c.ev("({title:document.getElementById('p44Title').innerText, h:Math.round(document.getElementById('p44Dialog').getBoundingClientRect().height), docW:document.documentElement.scrollWidth, iw:innerWidth})")));
process.exit(0);
