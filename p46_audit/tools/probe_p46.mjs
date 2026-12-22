import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const c = await connect();
const OUT = "p46_audit/shots";
const base = "http://127.0.0.1:8765/index.html";
const log = (...a) => console.log(...a);
const snap = async () => c.ev(`(() => {
  const q=s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {t:Math.round(r.top+scrollY),h:Math.round(r.height),w:Math.round(r.width),disp:cs.display,vis:cs.visibility};};
  const box=document.getElementById('svcBox'), ql=document.getElementById('svcLinks'), links=[...ql.querySelectorAll('.qlink')], btn=document.getElementById('svcToggle');
  return {tab:document.documentElement.getAttribute('data-tab'), lang:document.documentElement.lang,
    collapsed:box.classList.contains('svc-collapsed'), box:q('#svcBox'), ql:q('#svcLinks'),
    qlDisplay:getComputedStyle(ql).display, linkRects:links.filter(a=>a.getClientRects().length>0 && a.getBoundingClientRect().height>0).length,
    btn:q('#svcToggle'), btnDisp:getComputedStyle(btn).display, btnText:btn.innerText.replace(/\\s+/g,' ').trim(),
    ariaExpanded:btn.getAttribute('aria-expanded'), ariaControls:btn.getAttribute('aria-controls'), ctrlExists:!!document.getElementById(btn.getAttribute('aria-controls')),
    boxH:Math.round(box.getBoundingClientRect().height), docH:document.documentElement.scrollHeight, docW:document.documentElement.scrollWidth, iw:innerWidth};
})()`);

await c.viewport(390, 844, true); await c.media("light");
await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(500);
log("M390_OPEN", JSON.stringify(await snap()));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_390_zh_open.png");

await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(350);
log("M390_COLLAPSED", JSON.stringify(await snap()));
await c.shot(OUT + "/p46_390_zh_collapsed.png");
await c.ev("window.scrollTo(0,0); true"); await sleep(150); await c.shot(OUT + "/p46_390_zh_collapsed_top.png");

await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(300);
log("M390_REOPEN", JSON.stringify(await snap()));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_390_zh_reopen.png");

// default open on every reload, even after being collapsed in the previous page
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(200);
log("M390_COLLAPSED_BEFORE_RELOAD", JSON.stringify(await snap()));
await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(450);
log("M390_RELOAD_DEFAULT_OPEN", JSON.stringify(await snap()));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_390_zh_reload_open.png");

// keyboard toggle + focus
await c.ev("document.getElementById('svcToggle').focus(); true"); await sleep(120);
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(250);
const k = await c.ev("(() => { const b=document.getElementById('svcToggle'); const cs=getComputedStyle(b); return {focused:document.activeElement===b, outline:cs.outlineStyle, shadow:cs.boxShadow, aria:b.getAttribute('aria-expanded')}; })()");
log("KEYBOARD", JSON.stringify(k));
await c.shot(OUT + "/p46_390_zh_collapsed_focus.png");
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(150);

// 320px narrow
await c.viewport(320, 700, true); await sleep(300);
log("M320_OPEN", JSON.stringify(await snap()));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_320_zh_open.png");

// EN at 390: label switches on toggle
await c.viewport(390, 844, true); await c.nav(base + "?lang=en&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(500);
log("EN_OPEN", JSON.stringify(await snap()));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_390_en_open.png");
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(300);
log("EN_COLLAPSED", JSON.stringify(await snap()));
await c.shot(OUT + "/p46_390_en_collapsed.png");

// AR RTL
await c.nav(base + "?lang=ar&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(500);
log("AR_OPEN", JSON.stringify(await snap()));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_390_ar_open.png");
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(300);
await c.shot(OUT + "/p46_390_ar_collapsed.png");
log("AR_COLLAPSED", JSON.stringify(await snap()));

// dark zh at 390
await c.media("dark"); await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(500);
const dark = await c.ev(`(() => { const b=document.getElementById('svcToggle'), a=document.getElementById('svcLinks').querySelector('.qlink'), bx=document.getElementById('svcBox'); return {btnBg:getComputedStyle(b).backgroundColor,btnColor:getComputedStyle(b).color,btnBorder:getComputedStyle(b).borderColor,cardBg:getComputedStyle(bx).backgroundImage.slice(0,70),docW:document.documentElement.scrollWidth}; })()`);
log("DARK", JSON.stringify(dark));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_390_zh_dark_open.png");
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(300);
await c.shot(OUT + "/p46_390_zh_dark_collapsed.png");
await c.media("light");

// desktop 1280: toggle hidden, links visible
await c.viewport(1280, 1000, false); await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(500);
log("DESKTOP", JSON.stringify(await snap()));
await c.shot(OUT + "/p46_1280_zh_desktop.png");

// 768: still desktop layout; toggle hidden
await c.viewport(768, 1000, false); await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(500);
log("T768", JSON.stringify(await snap()));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_768_zh.png");

// other tabs at 390: header/toggle present; works
await c.viewport(390, 844, true); await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(450);
await c.ev("document.getElementById('tabNewBtn').click(); true"); await sleep(300);
log("NEW_TAB", JSON.stringify(await snap()));
await c.shot(OUT + "/p46_390_zh_newtab.png");
await c.ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(300);
log("INFO_TAB", JSON.stringify(await snap()));
await c.shot(OUT + "/p46_390_zh_infotab.png");

// trip tab hides the card
await c.ev("document.getElementById('tabTripBtn').click(); true"); await sleep(300);
log("TRIP_TAB", JSON.stringify(await snap()));
log("ERRS", JSON.stringify(c.errs));
process.exit(0);
