import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const c = await connect();
const OUT = "p43_audit/shots";
const base = "http://127.0.0.1:8765/index.html";
const log = (...a) => console.log(...a);
await c.viewport(390, 844, true); await c.media("light");
await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(500);
const m390 = await c.ev(`(() => {
  const q=s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return {t:Math.round(r.top+scrollY),h:Math.round(r.height),w:Math.round(r.width),disp:getComputedStyle(e).display,vis:getComputedStyle(e).visibility};};
  const box=document.getElementById('svcBox'), ql=box.querySelector('.quick-links'), links=[...ql.querySelectorAll('.qlink')];
  const vis=links.filter(a=>a.getClientRects().length>0);
  return {tab:document.documentElement.getAttribute('data-tab'), box:q('#svcBox'), head:q('.svc-head'), ql:q('#svcBox .quick-links'), n:links.length, nvis:vis.length,
    heads:{k:document.querySelector('.svc-head .trip-links-kicker').textContent.trim(), t:document.getElementById('svcTitle').textContent.trim(), s:document.querySelector('.svc-head .trip-links-sub').textContent.trim()},
    links:vis.map(a=>a.innerText.replace(/\\s+/g,' ').trim()), linkH: Math.round(links[0].getBoundingClientRect().height),
    svcBg:getComputedStyle(box).backgroundImage.slice(0,70), svcBorder:getComputedStyle(box).borderColor, svcRadius:getComputedStyle(box).borderRadius,
    linkColor:getComputedStyle(links[0]).color, linkBg:getComputedStyle(links[0]).backgroundColor,
    docW:document.documentElement.scrollWidth, iw:innerWidth, overX: [...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect(); return r.width>0 && r.right>innerWidth+1 && getComputedStyle(e).position!=='fixed'}).slice(0,8).map(e=>e.className||e.tagName)};
})()`);
log("M390", JSON.stringify(m390));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p43_390_zh_top.png");
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8 + 360); true"); await sleep(200);
await c.shot(OUT + "/p43_390_zh_links.png");
await c.media("dark"); await sleep(300);
const m390d = await c.ev(`(() => { const b=document.getElementById('svcBox'); const a=b.querySelector('.qlink'); const t=document.getElementById('svcTitle'); return {svcBg:getComputedStyle(b).backgroundImage.slice(0,70), svcBorder:getComputedStyle(b).borderColor, title:getComputedStyle(t).color, linkBg:getComputedStyle(a).backgroundColor, linkColor:getComputedStyle(a).color, linkBorder:getComputedStyle(a).borderColor, docW:document.documentElement.scrollWidth}; })()`);
log("M390DARK", JSON.stringify(m390d));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p43_390_zh_dark.png");
await c.media("light");
// other tabs, 390
for (const t of ["trip", "new", "info"]) {
  await c.nav(base + "?lang=zh&tab=" + t + "&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(350);
  const r = await c.ev(`(() => { const b=document.getElementById('svcBox'), h=document.querySelector('.svc-head'), ql=document.getElementById('svcBox .quick-links'); const q=s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return {t:Math.round(r.top+scrollY),h:Math.round(r.height),disp:getComputedStyle(e).display};}; return {tab:document.documentElement.getAttribute('data-tab'), boxDisp:getComputedStyle(b).display, headDisp:getComputedStyle(h).display, qlDisp:ql?getComputedStyle(ql).display:null, tripWrap: !!document.getElementById('tripLinksWrap') ? getComputedStyle(document.getElementById('tripLinksWrap')).display : null, nvis:[...document.querySelectorAll('#svcBox .quick-links .qlink')].filter(a=>a.getClientRects().length>0).length, docW:document.documentElement.scrollWidth, iw:innerWidth, svcBox:q('#svcBox')}; })()`);
  log("TAB", t, JSON.stringify(r));
  if (t === "trip") await c.shot(OUT + "/p43_390_trip.png");
  if (t === "info") await c.shot(OUT + "/p43_390_info.png");
}
// desktop 1280 + 1440
await c.viewport(1280, 1000, false); await c.nav(base + "?lang=zh&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(400);
const d = await c.ev(`(() => { const b=document.getElementById('svcBox'), h=document.querySelector('.svc-head'), ql=b.querySelector('.quick-links'), links=[...ql.querySelectorAll('.qlink')]; const r=ql.getBoundingClientRect(); const tops=links.map(a=>Math.round(a.getBoundingClientRect().top)); return {boxDisp:getComputedStyle(b).display, headDisp:getComputedStyle(h).display, qlDisp:getComputedStyle(ql).display, qlH:Math.round(r.height), qlW:Math.round(r.width), rows:[...new Set(tops)].length, n:links.length, vis:links.filter(a=>a.getClientRects().length>0).length, docW:document.documentElement.scrollWidth, iw:innerWidth}; })()`);
log("D1280", JSON.stringify(d));
await c.shot(OUT + "/p43_1280_zh_desktop.png");
// German + Arabic 390
await c.viewport(390, 844, true);
for (const lang of ["de", "ar"]) {
  await c.nav(base + "?lang=" + lang + "&nostats=1&_=" + Date.now()); await c.waitReady(); await sleep(400);
  const r = await c.ev(`(() => { const b=document.getElementById('svcBox'); const r=b.getBoundingClientRect(); return {title:document.getElementById('svcTitle').textContent.trim(), kicker:document.querySelector('.svc-head .trip-links-kicker').textContent.trim(), sub:document.querySelector('.svc-head .trip-links-sub').textContent.trim(), h:Math.round(r.height), docW:document.documentElement.scrollWidth, iw:innerWidth, dir:document.documentElement.dir}; })()`);
  log("LANG", lang, JSON.stringify(r));
  await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
  await c.shot(OUT + "/p43_390_" + lang + ".png");
}
log("ERRS", JSON.stringify(c.errs));
process.exit(0);
