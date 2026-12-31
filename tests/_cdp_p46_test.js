// P46/P47 CDP：手机端「出行与预订工具」卡收放按钮。
// P47 起：每次打开/刷新都默认折叠（不记忆）；点展开后可选链接、再收起回紧凑条；桌面保持内联条；多语/RTL/深色。
// Local server 8765 + Chrome 9222. 复用已有翻译 key，无新增翻译。
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const BASE = "http://127.0.0.1:8765/index.html";
let pass = 0, fail = 0; const fails = [];
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; fails.push(name); console.log("FAIL", name, extra); } };
const c = await connect();
const stamp = Date.now();
const url = (q) => `${BASE}?${q}&nostats=1&p47t=${stamp}`;
async function load(lang, extra = "") { await c.nav(url(`lang=${lang}${extra}`)); await c.waitReady(); await sleep(450); }
async function state() {
  return await c.ev(`(() => {
    const q=s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {t:Math.round(r.top+scrollY), h:Math.round(r.height), w:Math.round(r.width), x:Math.round(r.x), disp:cs.display, bg:cs.backgroundColor, color:cs.color, border:cs.borderTopColor};};
    const box=document.getElementById('svcBox'), ql=document.getElementById('svcLinks'), btn=document.getElementById('svcToggle');
    const links=[...ql.querySelectorAll('.qlink')]; const vis=links.filter(a=>a.getClientRects().length>0 && a.getBoundingClientRect().height>0);
    return {tab:document.documentElement.getAttribute('data-tab'), lang:document.documentElement.lang, dir:getComputedStyle(document.documentElement).direction,
      collapsed:box.classList.contains('svc-collapsed'), box:q('#svcBox'), ql:q('#svcLinks'), qlDisplay:getComputedStyle(ql).display,
      n:links.length, nvis:vis.length, minLinkH:vis.length?Math.min(...vis.map(a=>Math.round(a.getBoundingClientRect().height))):0,
      btn:q('#svcToggle'), btnText:btn.innerText.replace(/\\s+/g,' ').trim(), ariaExpanded:btn.getAttribute('aria-expanded'),
      ariaControls:btn.getAttribute('aria-controls'), ctrlExists:!!document.getElementById(btn.getAttribute('aria-controls')),
      head:q('#svcBox .svc-head'), title:q('#svcTitle'), titleText:document.getElementById('svcTitle').textContent.trim(),
      docH:document.documentElement.scrollHeight, docW:document.documentElement.scrollWidth, iw:innerWidth,
      over:[...document.querySelectorAll('#svcBox *')].filter(x=>{const b=x.getBoundingClientRect(); return b.width>0 && (b.right>innerWidth+1 || b.left<-1)}).slice(0,5).map(x=>x.className||x.tagName),
      svcKeys:Object.keys(localStorage).filter(k=>/p46|p47|svc/i.test(k))};
  })()`);
}
async function toBox() { await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200); }

// 0) clean start, 390 zh light, events tab — P47: initial = collapsed (no flash)
await c.nav(url("lang=zh")); await c.waitReady(); await sleep(200);
await c.ev("try{localStorage.removeItem('be_trips_v1'); localStorage.removeItem('be_lang_v2');}catch(e){}; true");
await c.viewport(390, 844, true); await c.media("light"); await load("zh");
const a = await state();
check("P47 390 zh 打开默认折叠", a.tab === "events" && a.collapsed && a.qlDisplay === "none" && a.n === 11 && a.nvis === 0 && a.box.h <= 120, JSON.stringify({ h: a.box.h, n: a.n, nvis: a.nvis, collapsed: a.collapsed }));
check("P47 390 zh 折叠态按钮为「展开」、aria-expanded=false、按钮可见且可点", a.btn.disp === "flex" && a.btn.h >= 34 && a.btn.w >= 60 && a.btnText === "展开 ▴" && a.ariaExpanded === "false" && a.ariaControls === "svcLinks" && a.ctrlExists, JSON.stringify(a.btn));
check("P47 390 zh 折叠时无横溢/无遗留本地键", a.over.length === 0 && a.docW <= a.iw + 1 && a.svcKeys.length === 0, JSON.stringify({ over: a.over, keys: a.svcKeys }));
check("P47 390 zh 按钮位于头部右上（与标题同行）", a.btn.x > a.iw / 2 && a.btn.t >= a.head.t && a.btn.t + a.btn.h <= a.head.t + a.head.h + 2, JSON.stringify({ btn: a.btn, head: a.head }));
await toBox();
await c.shot(OUT + "/p46_cdp_390_zh_default_collapsed.png");

// 1) click expand
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(320);
const b = await state();
check("P47 390 zh 点展开：11 链接可见、按钮变收起、aria=true", !b.collapsed && b.qlDisplay === "flex" && b.nvis === 11 && b.box.h >= 430 && b.btnText === "收起 ▴" && b.ariaExpanded === "true", JSON.stringify({ h: b.box.h, nvis: b.nvis, btn: b.btnText, aria: b.ariaExpanded }));
check("P47 390 zh 展开后链接完整（11 个 >=44px）且无横溢", b.minLinkH >= 44 && b.over.length === 0 && b.docW <= b.iw + 1, JSON.stringify({ minLinkH: b.minLinkH, over: b.over }));
await toBox();
await c.shot(OUT + "/p46_cdp_390_zh_open.png");

// 2) keyboard focus is visible; click again collapses
await c.ev("document.getElementById('svcToggle').focus(); true"); await sleep(100);
const fo = await c.ev("(() => { const b=document.getElementById('svcToggle'); const s=getComputedStyle(b); return {focused:document.activeElement===b, outline:s.outlineStyle, ow:s.outlineWidth, shadow:s.boxShadow}; })()");
check("P47 390 zh 键盘焦点可见", fo.focused && (fo.outline !== "none" || fo.shadow !== "none"), JSON.stringify(fo));
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(300);
const c0 = await state();
check("P47 390 zh 点收起：回到紧凑条、链接隐藏、按钮变展开", c0.collapsed && c0.qlDisplay === "none" && c0.nvis === 0 && c0.box.h <= 120 && c0.btnText === "展开 ▴" && c0.ariaExpanded === "false", JSON.stringify({ h: c0.box.h, nvis: c0.nvis, btn: c0.btnText }));

// 3) P47 core: expanded → RELOAD = collapsed again; nothing persisted
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(280);
const c1 = await state();
check("P47 展开后本地仍不写折叠/展开记忆 key", !c1.collapsed && c1.svcKeys.length === 0, JSON.stringify(c1.svcKeys));
await c.nav(url("lang=zh")); await c.waitReady(); await sleep(500);
const d = await state();
check("P47 展开状态下刷新页面：重新默认折叠（不记忆展开）", d.collapsed && d.qlDisplay === "none" && d.nvis === 0 && d.btnText === "展开 ▴" && d.ariaExpanded === "false" && d.box.h <= 120, JSON.stringify({ collapsed: d.collapsed, nvis: d.nvis, btn: d.btnText, h: d.box.h }));
await toBox();
await c.shot(OUT + "/p46_cdp_390_zh_reload_default_collapsed.png");

// 4) EN: default collapsed; toggle; reload collapsed
await load("en");
const e1 = await state();
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(300);
const e2 = await state();
check("P47 390 EN：默认 Expand、点击后 Collapse 与 11 链接", e1.collapsed && e1.ariaExpanded === "false" && e1.btnText === "Expand ▴" && !e2.collapsed && e2.ariaExpanded === "true" && e2.btnText === "Collapse ▴" && e2.nvis === 11, JSON.stringify({ open: e1.btnText, after: e2.btnText }));
await load("en");
const e3 = await state();
check("P47 390 EN 刷新：再次默认折叠（Expand）", e3.collapsed && e3.nvis === 0 && e3.btnText === "Expand ▴", JSON.stringify({ btn: e3.btnText }));
await toBox();
await c.shot(OUT + "/p46_cdp_390_en_default_collapsed.png");

// 5) AR RTL: default collapsed, localised button; expand works
await load("ar");
const ar1 = await state();
check("P47 390 ar：RTL 下按钮在标题左侧、文案阿拉伯文、默认折叠", ar1.dir === "rtl" && /[\u0600-\u06ff]/.test(ar1.btnText) && ar1.ariaExpanded === "false" && ar1.collapsed && ar1.nvis === 0 && ar1.btn.x < ar1.title.x && ar1.over.length === 0, JSON.stringify({ dir: ar1.dir, btn: ar1.btnText, bx: ar1.btn.x, tx: ar1.title.x }));
await toBox();
await c.shot(OUT + "/p46_cdp_390_ar_default_collapsed.png");
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(300);
const ar2 = await state();
check("P47 390 ar：可展开 11 链接且文案切换本地化、aria=true", !ar2.collapsed && ar2.nvis === 11 && ar2.btnText !== ar1.btnText && ar2.ariaExpanded === "true" && ar2.over.length === 0, JSON.stringify({ before: ar1.btnText, after: ar2.btnText, nvis: ar2.nvis }));
await toBox();
await c.shot(OUT + "/p46_cdp_390_ar_open.png");

// 6) dark 390: default collapsed; expand
await c.media("dark"); await load("zh");
const dk = await state();
check("P47 390 深色：按钮深底浅字且默认折叠", dk.btn.bg === "rgb(28, 36, 49)" && dk.btn.color === "rgb(204, 213, 225)" && dk.btn.border !== "rgb(234, 230, 222)" && dk.collapsed && dk.nvis === 0 && dk.over.length === 0, JSON.stringify({ bg: dk.btn.bg, color: dk.btn.color, border: dk.btn.border }));
await toBox();
await c.shot(OUT + "/p46_cdp_390_zh_dark_default_collapsed.png");
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(280);
await toBox();
await c.shot(OUT + "/p46_cdp_390_zh_dark_open.png");
await c.media("light");

// 7) desktop 1280: P63 统一为紧凑折叠条（默认收起，可展开 11 链接）
await c.viewport(1280, 1000, false); await load("zh");
const w = await state();
check("P47 1280 桌面：P63 紧凑条默认折叠、按钮可见、无横溢", w.btn.disp === "flex" && w.head.disp === "flex" && w.n === 11 && w.nvis === 0 && w.qlDisplay === "none" && w.box.h <= 120 && w.over.length === 0, JSON.stringify({ btn: w.btn.disp, head: w.head.disp, h: w.box.h, nvis: w.nvis, collapsed: w.collapsed }));
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(280);
const w2 = await state();
check("P47 1280 桌面：点击展开 11 链接、无横溢", w2.nvis === 11 && w2.qlDisplay === "flex" && w2.over.length === 0 && w2.docW <= w2.iw + 1, JSON.stringify({ h: w2.box.h, nvis: w2.nvis, docW: w2.docW }));
await c.shot(OUT + "/p46_cdp_1280_zh_desktop.png");

// 8) 768 desktop layout: P63 同一紧凑条
await c.viewport(768, 1000, false); await load("zh");
const t7 = await state();
check("P47 768：P63 紧凑条默认折叠、按钮可见", t7.btn.disp === "flex" && t7.head.disp === "flex" && t7.nvis === 0 && t7.collapsed && t7.over.length === 0, JSON.stringify({ btn: t7.btn.disp, nvis: t7.nvis, docW: t7.docW, iw: t7.iw }));
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(280);
const t7b = await state();
check("P47 768：点击展开 11 链接、无横溢", t7b.nvis === 11 && t7b.over.length === 0 && t7b.docW <= t7b.iw + 1, JSON.stringify({ nvis: t7b.nvis, docW: t7b.docW, iw: t7b.iw }));

// 9) 320 narrow: default collapsed; expand works, no overflow
await c.viewport(320, 700, true); await load("zh");
const n3 = await state();
check("P47 320 窄屏默认折叠、无横溢、按钮 >=34px", n3.collapsed && n3.nvis === 0 && n3.docW <= n3.iw + 1 && n3.btn.disp === "flex" && n3.btn.h >= 34 && n3.over.length === 0, JSON.stringify({ docW: n3.docW, iw: n3.iw, h: n3.box.h, over: n3.over }));
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(280);
const n4 = await state();
check("P47 320 窄屏展开：11 链接、无横溢", n4.nvis === 11 && n4.docW <= n4.iw + 1 && n4.over.length === 0, JSON.stringify({ docW: n4.docW, nvis: n4.nvis }));
await toBox();
await c.shot(OUT + "/p46_cdp_320_zh_open.png");

// 10) other tabs: default collapsed; toggle works; trip hides card
await c.viewport(390, 844, true); await load("zh");
await c.ev("document.getElementById('tabNewBtn').click(); true"); await sleep(280);
const nt1 = await state();
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(250);
const nt = await state();
check("P47 390 新活动页：默认折叠、可展开（复用同一开关）", nt1.tab === "new" && nt1.collapsed && nt1.nvis === 0 && !nt.collapsed && nt.nvis === 11 && nt.btn.disp === "flex", JSON.stringify({ tab: nt.tab, before: nt1.collapsed, after: nt.collapsed }));
await c.shot(OUT + "/p46_cdp_390_zh_newtab_open.png");
await c.ev("document.getElementById('tabTripBtn').click(); true"); await sleep(280);
const tt = await state();
check("P47 390 trip：工具卡仍整卡隐藏", tt.tab === "trip" && tt.box.disp === "none" && tt.box.h === 0, JSON.stringify({ box: tt.box.disp }));

// 11) JS errors
check("P47 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 5)));

console.log(`P46/P47 CDP: ${pass}/${pass + fail} pass` + (fails.length ? `, fails: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);
