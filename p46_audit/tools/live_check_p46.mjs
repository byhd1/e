// P46 live browser check（由 _cdp_p46_test.js 适配；真实线上站）：手机端「出行与预订工具」卡收放按钮；默认展开、再次打开仍默认展开；桌面保持内联条；多语/RTL/深色
// Local server 8765 + Chrome 9222. 复用已有翻译 key，无新增翻译。
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots_live";
fs.mkdirSync(OUT, { recursive: true });
const BASE = "https://byhd1.github.io/e/index.html";
let pass = 0, fail = 0; const fails = [];
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; fails.push(name); console.log("FAIL", name, extra); } };
const c = await connect();
const stamp = Date.now();
const url = (q) => `${BASE}?${q}&nostats=1&p46t=${stamp}`;
async function load(lang, extra = "") { await c.nav(url(`lang=${lang}${extra}`)); await c.waitReady(); await sleep(450); }
async function state() {
  return await c.ev(`(() => {
    const q=s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {t:Math.round(r.top+scrollY), h:Math.round(r.height), w:Math.round(r.width), x:Math.round(r.x), disp:cs.display, vis:cs.visibility, bg:cs.backgroundColor, color:cs.color, border:cs.borderTopColor};};
    const box=document.getElementById('svcBox'), ql=document.getElementById('svcLinks'), btn=document.getElementById('svcToggle');
    const links=[...ql.querySelectorAll('.qlink')]; const vis=links.filter(a=>a.getClientRects().length>0 && a.getBoundingClientRect().height>0);
    return {tab:document.documentElement.getAttribute('data-tab'), lang:document.documentElement.lang, dir:getComputedStyle(document.documentElement).direction,
      collapsed:box.classList.contains('svc-collapsed'), box:q('#svcBox'), ql:q('#svcLinks'), qlDisplay:getComputedStyle(ql).display,
      n:links.length, nvis:vis.length, minLinkH:links.length?Math.min(...links.map(a=>Math.round(a.getBoundingClientRect().height))):0,
      btn:q('#svcToggle'), btnText:btn.innerText.replace(/\\s+/g,' ').trim(), ariaExpanded:btn.getAttribute('aria-expanded'),
      ariaControls:btn.getAttribute('aria-controls'), ctrlExists:!!document.getElementById(btn.getAttribute('aria-controls')),
      head:q('#svcBox .svc-head'), title:q('#svcTitle'), titleText:document.getElementById('svcTitle').textContent.trim(),
      docH:document.documentElement.scrollHeight, docW:document.documentElement.scrollWidth, iw:innerWidth,
      over:[...document.querySelectorAll('#svcBox *')].filter(x=>{const b=x.getBoundingClientRect(); return b.width>0 && (b.right>innerWidth+1 || b.left<-1)}).slice(0,5).map(x=>x.className||x.tagName),
      svcKeys:Object.keys(localStorage).filter(k=>/p46|svc/i.test(k))};
  })()`);
}

// 0) clean start, 390 zh light, events tab
await c.nav(url("lang=zh")); await c.waitReady(); await sleep(200);
await c.ev("try{localStorage.removeItem('be_trips_v1'); localStorage.removeItem('be_lang_v2');}catch(e){}; true");
await c.viewport(390, 844, true); await c.media("light"); await load("zh");
const a = await state();
check("P46 390 zh 打开默认展开", a.tab === "events" && !a.collapsed && a.box.disp === "block" && a.qlDisplay === "flex" && a.n === 11 && a.nvis === 11 && a.box.h >= 430, JSON.stringify({ h: a.box.h, n: a.n, nvis: a.nvis }));
check("P46 390 zh 收放按钮可见、已展开、可访问", a.btn.disp === "flex" && a.btn.h >= 40 && a.btn.w >= 60 && a.btnText === "收起 ▴" && a.ariaExpanded === "true" && a.ariaControls === "svcLinks" && a.ctrlExists, JSON.stringify(a.btn));
check("P46 390 zh 默认展开时 11 个链接均 >=44px 且无横溢", a.minLinkH >= 44 && a.over.length === 0 && a.docW <= a.iw + 1, JSON.stringify({ minLinkH: a.minLinkH, over: a.over, docW: a.docW }));
check("P46 390 zh 按钮位于头部右上（与标题同行，x 在卡片右半）", a.btn.x > a.iw / 2 && a.btn.t >= a.head.t && a.btn.t + a.btn.h <= a.head.t + a.head.h + 2, JSON.stringify({ btn: a.btn, head: a.head }));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(220);
await c.shot(OUT + "/p46_live_390_zh_open.png");

// 1) collapse
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(320);
const b = await state();
check("P46 390 zh 点收起：折叠、隐藏 11 个链接、按钮变展开", b.collapsed && b.qlDisplay === "none" && b.nvis === 0 && b.box.h <= 120 && b.btnText === "展开 ▴" && b.ariaExpanded === "false", JSON.stringify({ h: b.box.h, nvis: b.nvis, btn: b.btnText, aria: b.ariaExpanded }));
check("P46 390 zh 折叠后页面高度减少、无横溢", b.docH <= a.docH - 300 && b.over.length === 0 && b.docW <= b.iw + 1, JSON.stringify({ before: a.docH, after: b.docH, docW: b.docW }));
await c.shot(OUT + "/p46_live_390_zh_collapsed.png");

// 2) keyboard-focused toggle (focus ring) + reopen
await c.ev("document.getElementById('svcToggle').focus(); true"); await sleep(100);
const fo = await c.ev("(() => { const b=document.getElementById('svcToggle'); const s=getComputedStyle(b); return {focused:document.activeElement===b, outline:s.outlineStyle, ow:s.outlineWidth, shadow:s.boxShadow}; })()");
check("P46 390 zh 键盘焦点可见", fo.focused && (fo.outline !== "none" || fo.shadow !== "none"), JSON.stringify(fo));
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(320);
const r = await state();
check("P46 390 zh 再次点击展开：恢复 11 个链接与收起文案", !r.collapsed && r.qlDisplay === "flex" && r.nvis === 11 && r.box.h >= 430 && r.btnText === "收起 ▴" && r.ariaExpanded === "true", JSON.stringify({ h: r.box.h, nvis: r.nvis, btn: r.btnText }));
await c.shot(OUT + "/p46_live_390_zh_reopen.png");

// 3) collapse then reload: every page open must start expanded; nothing persisted
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(250);
const c1 = await state();
check("P46 折叠态不写入本地存储（无 p46/svc key）", c1.collapsed && c1.svcKeys.length === 0, JSON.stringify(c1.svcKeys));
await c.nav(url("lang=zh")); await c.waitReady(); await sleep(450);
const d = await state();
check("P46 折叠后重新打开网页：仍默认展开（11 链接可见）", !d.collapsed && d.qlDisplay === "flex" && d.nvis === 11 && d.btnText === "收起 ▴" && d.ariaExpanded === "true", JSON.stringify({ nvis: d.nvis, btn: d.btnText }));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_live_390_zh_reload_default_open.png");

// 4) EN
await load("en");
const e1 = await state();
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(280);
const e2 = await state();
check("P46 390 EN：Collapse/Expand 文案与 aria 正确", e1.btnText === "Collapse ▴" && e1.ariaExpanded === "true" && e2.btnText === "Expand ▴" && e2.ariaExpanded === "false" && e2.nvis === 0 && e2.collapsed, JSON.stringify({ open: e1.btnText, collapsed: e2.btnText }));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_live_390_en_collapsed.png");

// 5) AR RTL
await load("ar");
const ar1 = await state();
check("P46 390 ar：RTL 下按钮在标题左侧、文案阿拉伯文、默认展开", ar1.dir === "rtl" && /[\u0600-\u06ff]/.test(ar1.btnText) && ar1.ariaExpanded === "true" && ar1.nvis === 11 && ar1.btn.x < ar1.title.x && ar1.over.length === 0, JSON.stringify({ dir: ar1.dir, btn: ar1.btnText, bx: ar1.btn.x, tx: ar1.title.x }));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_live_390_ar_open.png");
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(280);
const ar2 = await state();
check("P46 390 ar：可折叠且展开/折叠文案本地化", ar2.collapsed && ar2.nvis === 0 && ar2.btnText !== ar1.btnText && ar2.ariaExpanded === "false", JSON.stringify({ open: ar1.btnText, col: ar2.btnText }));
await c.shot(OUT + "/p46_live_390_ar_collapsed.png");

// 6) dark 390
await c.media("dark"); await load("zh");
const dk = await state();
check("P46 390 深色：按钮深底浅蓝字且默认展开", dk.btn.bg === "rgb(22, 28, 39)" && /^rgb\(184, 198, 255\)$/.test(dk.btn.color) && dk.btn.border !== "rgb(234, 230, 222)" && dk.nvis === 11 && dk.over.length === 0, JSON.stringify({ bg: dk.btn.bg, color: dk.btn.color, border: dk.btn.border }));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_live_390_zh_dark_open.png");
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(280);
await c.shot(OUT + "/p46_live_390_zh_dark_collapsed.png");
await c.media("light");

// 7) desktop 1280: toggle hidden; inline strip unchanged
await c.viewport(1280, 1000, false); await load("zh");
const w = await state();
check("P46 1280 桌面：收放按钮隐藏、桌面内联 11 链接保持不变", w.btn.disp === "none" && w.head.disp === "none" && w.n === 11 && w.nvis === 11 && w.qlDisplay === "flex" && w.box.h <= 100 && w.over.length === 0, JSON.stringify({ btn: w.btn.disp, head: w.head.disp, h: w.box.h, nvis: w.nvis }));
await c.shot(OUT + "/p46_live_1280_zh_desktop.png");

// 8) 768 desktop layout; toggle hidden
await c.viewport(768, 1000, false); await load("zh");
const t7 = await state();
check("P46 768：仍为桌面内联布局，按钮隐藏、11 链接可见", t7.btn.disp === "none" && t7.nvis === 11 && t7.over.length === 0, JSON.stringify({ btn: t7.btn.disp, nvis: t7.nvis, docW: t7.docW, iw: t7.iw }));

// 9) 320 narrow
await c.viewport(320, 700, true); await load("zh");
const n3 = await state();
check("P46 320 窄屏：无横溢、按钮与 11 链接完整", n3.docW <= n3.iw + 1 && n3.nvis === 11 && n3.btn.disp === "flex" && n3.btn.h >= 40 && n3.over.length === 0, JSON.stringify({ docW: n3.docW, iw: n3.iw, h: n3.box.h, over: n3.over }));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(200);
await c.shot(OUT + "/p46_live_320_zh_open.png");

// 10) other tabs: toggle exists & works; trip hides card
await c.viewport(390, 844, true); await load("zh");
await c.ev("document.getElementById('tabNewBtn').click(); true"); await sleep(280);
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(250);
const nt = await state();
check("P46 390 新活动页：工具卡可收起（复用同一开关）", nt.tab === "new" && nt.collapsed && nt.nvis === 0 && nt.btn.disp === "flex", JSON.stringify({ tab: nt.tab, col: nt.collapsed }));
await c.shot(OUT + "/p46_live_390_zh_newtab_collapsed.png");
await c.ev("document.getElementById('tabTripBtn').click(); true"); await sleep(280);
const tt = await state();
check("P46 390 trip：工具卡仍整卡隐藏", tt.tab === "trip" && tt.box.disp === "none" && tt.box.h === 0, JSON.stringify({ box: tt.box.disp }));

// 11) JS errors
check("P46 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 5)));

console.log(`P46 CDP: ${pass}/${pass + fail} pass` + (fails.length ? `, fails: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);

