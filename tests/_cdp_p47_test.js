// P47 CDP：手机端「出行与预订工具」不再默认展开——每次打开/刷新都是折叠的，不记忆；
// 展开仍可用（11 链接），桌面内联条不受影响。Local 8765 + Chrome 9222.
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";
const OUT = "p12_audit/shots"; fs.mkdirSync(OUT, { recursive: true });
const BASE = "http://127.0.0.1:8765/index.html";
let pass = 0, fail = 0; const fails = [];
const check = (n, ok, x = "") => { if (ok) { pass++; console.log("PASS", n, x); } else { fail++; fails.push(n); console.log("FAIL", n, x); } };
const c = await connect(); const stamp = Date.now();
const url = (q) => `${BASE}?${q}&nostats=1&p47probe=${stamp}`;
async function load(lang, extra = "") { await c.nav(url(`lang=${lang}${extra}`)); await c.waitReady(); await sleep(420); }
const st = () => c.ev(`(() => {
  const box=document.getElementById('svcBox'), ql=document.getElementById('svcLinks'), btn=document.getElementById('svcToggle');
  const links=[...ql.querySelectorAll('.qlink')]; const vis=links.filter(a=>a.getClientRects().length>0 && a.getBoundingClientRect().height>0);
  return {collapsed:box.classList.contains('svc-collapsed'), n:links.length, nvis:vis.length,
    qlDisp:getComputedStyle(ql).display, h:Math.round(box.getBoundingClientRect().height),
    btnText:btn.innerText.replace(/\\s+/g,' ').trim(), aria:btn.getAttribute('aria-expanded'),
    btnDisp:getComputedStyle(btn).display, tab:document.documentElement.getAttribute('data-tab'),
    docW:document.documentElement.scrollWidth, iw:innerWidth,
    keys:Object.keys(localStorage).filter(k=>/p46|p47|svc/i.test(k))};
})()`);
async function expand() { await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(260); }
async function toBox() { await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top+scrollY-8); true"); await sleep(150); }

await c.viewport(390, 844, true); await c.media("light");
await c.nav(url("lang=zh")); await c.waitReady(); await sleep(200);
await c.ev("try{localStorage.removeItem('be_trips_v1'); localStorage.removeItem('be_lang_v2');}catch(e){}; true");

// 1) three consecutive fresh loads: always collapsed
for (let i = 1; i <= 3; i++) {
  await load("zh"); const s = await st();
  check(`P47 第 ${i} 次打开：默认折叠`, s.collapsed && s.qlDisp === "none" && s.nvis === 0 && s.n === 11 && s.h <= 120 && s.btnText === "展开 ▴" && s.aria === "false", JSON.stringify({ i, h: s.h, nvis: s.nvis }));
  if (i === 1) { await toBox(); await c.shot(OUT + "/p47_cdp_390_zh_load1_collapsed.png"); }
}
await load("zh");
const s0 = await st();
// 2) expand works and persists NOTHING
await expand(); const s1 = await st();
check("P47 390 zh 点击后展开 11 链接、文案/aria 切到收起", !s1.collapsed && s1.qlDisp === "flex" && s1.nvis === 11 && s1.h >= 430 && s1.btnText === "收起 ▴" && s1.aria === "true", JSON.stringify({ h: s1.h, nvis: s1.nvis, btn: s1.btnText }));
check("P47 展开后不写任何本地记忆 key", s1.keys.length === 0, JSON.stringify(s1.keys));
await toBox(); await c.shot(OUT + "/p47_cdp_390_zh_expanded.png");

// 3) reload while expanded => collapsed; repeat expand+reload
await load("zh"); const s2 = await st();
check("P47 展开状态下刷新页面 → 恢复默认折叠", s2.collapsed && s2.nvis === 0 && s2.btnText === "展开 ▴" && s2.aria === "false" && s0.collapsed, JSON.stringify({ h: s2.h, nvis: s2.nvis }));
await expand(); await load("zh"); const s3 = await st();
check("P47 再次展开并刷新 → 仍折叠（行为一致）", s3.collapsed && s3.nvis === 0 && s3.aria === "false");
await toBox(); await c.shot(OUT + "/p47_cdp_390_zh_reload_collapsed.png");

// 4) collapse state should not leak to the first paint: DOM attrs in served HTML (static) + button initial text
const staticHtml = fs.readFileSync("site/index.html", "utf8");
check("P47 静态 HTML 首屏即 svc-collapsed/aria=false/Развернуть（无先展开闪烁）",
  staticHtml.includes('<div class="svc-box svc-collapsed" id="svcBox" role="region" aria-labelledby="svcTitle">') &&
  staticHtml.includes('id="svcToggle" aria-expanded="false" aria-controls="svcLinks"') &&
  staticHtml.includes('<span id="svcToggleTxt">Развернуть</span>'));

// 5) language variants: all start collapsed, localised
for (const lang of ["en", "ar", "ru", "de"]) {
  await load(lang); const s = await st();
  const before = s.btnText;
  await expand(); const s2 = await st();
  check(`P47 390 ${lang}：默认折叠→点击展开，文案本地化且切换`, s.collapsed && s.nvis === 0 && s.aria === "false" && s2.nvis === 11 && s2.aria === "true" && s2.btnText !== before && s2.btnText.length > 0, JSON.stringify({ before, after: s2.btnText }));
  if (lang === "ar") { await toBox(); await c.shot(OUT + "/p47_cdp_390_ar_expanded.png"); }
  await load(lang); const s3 = await st();
  check(`P47 390 ${lang}：刷新后再次折叠`, s3.collapsed && s3.nvis === 0 && s3.btnText === before);
}

// 6) after switching tab then back: still the current state (collapsed) — not persisted across reload anyway
await load("zh");
await c.ev("document.getElementById('tabNewBtn').click(); true"); await sleep(250);
const n0 = await st();
check("P47 新活动页首次进入也是折叠", n0.tab === "new" && n0.collapsed && n0.nvis === 0);
await expand(); const n1 = await st();
check("P47 新活动页可展开 11 链接", n1.nvis === 11 && !n1.collapsed);
await load("zh"); const n2 = await st();
check("P47 新活动页展开后刷新 → 折叠", n2.tab === "events" && n2.collapsed && n2.nvis === 0);

// 7) dark mobile: default collapsed, expand
await c.media("dark"); await load("zh");
const dk = await st();
check("P47 390 深色：默认折叠", dk.collapsed && dk.nvis === 0 && dk.btnText === "展开 ▴");
await toBox(); await c.shot(OUT + "/p47_cdp_390_zh_dark_collapsed.png");
await expand(); await toBox(); await c.shot(OUT + "/p47_cdp_390_zh_dark_expanded.png");
await c.media("light");

// 8) 320 narrow
await c.viewport(320, 700, true); await load("zh");
const n3 = await st();
check("P47 320：默认折叠且无横溢", n3.collapsed && n3.nvis === 0 && n3.docW <= n3.iw + 1);
await expand(); const n4 = await st();
check("P47 320：展开 11 链接无横溢", n4.nvis === 11 && n4.docW <= n4.iw + 1 && n4.h >= 450);

// 9) P63: desktop uses the same compact collapsed bar; expand reveals 11 links
for (const [w, h] of [[768, 1000], [1280, 1000], [1440, 900]]) {
  await c.viewport(w, h, false); await load("zh"); const d0 = await st();
  check(`P47 ${w} 桌面：P63 紧凑条默认折叠、按钮可见`, d0.collapsed && d0.nvis === 0 && d0.btnDisp !== "none" && d0.h <= 120, JSON.stringify({ h: d0.h, nvis: d0.nvis, btn: d0.btnDisp }));
  await expand(); const d = await st();
  check(`P47 ${w} 桌面：点击展开后 11 链接可见、无横溢`, !d.collapsed && d.nvis === 11 && d.qlDisp === "flex" && d.docW <= d.iw + 1, JSON.stringify({ h: d.h, nvis: d.nvis }));
}
await c.shot(OUT + "/p47_cdp_1280_zh_desktop.png");

check("P47 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 5)));
console.log(`P47 CDP: ${pass}/${pass + fail} pass` + (fails.length ? `, fails: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);
