// P47 live browser check（真实线上站）：手机端「出行与预订工具」默认折叠；展开→刷新→折叠；无 storage；多语/RTL/深色/320/桌面
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const OUT = "p12_audit/shots_live"; fs.mkdirSync(OUT, { recursive: true });
const BASE = "https://byhd1.github.io/e/";
let pass = 0, fail = 0; const fails = [];
const check = (n, ok, x = "") => { if (ok) { pass++; console.log("PASS", n, x); } else { fail++; fails.push(n); console.log("FAIL", n, x); } };
const c = await connect(); const stamp = Date.now();
const url = (q) => `${BASE}?${q}&nostats=1&p47live=${stamp}`;
async function load(lang, extra = "") { await c.nav(url(`lang=${lang}${extra}`)); await c.waitReady(); await sleep(500); }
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
async function expand() { await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(280); }
async function toBox() { await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top+scrollY-8); true"); await sleep(200); }
await c.viewport(390, 844, true); await c.media("light");
await c.nav(url("lang=zh")); await c.waitReady(); await sleep(200);
await c.ev("try{localStorage.removeItem('be_trips_v1'); localStorage.removeItem('be_lang_v2');}catch(e){}; true");

// 1) fresh loads always collapsed
for (let i = 1; i <= 2; i++) {
  await load("zh"); const s = await st();
  check(`P47 live 第 ${i} 次打开默认折叠`, s.tab === "events" && s.collapsed && s.qlDisp === "none" && s.nvis === 0 && s.n === 11 && s.h <= 120 && s.aria === "false" && s.btnText === "展开 ▴", JSON.stringify({ h: s.h, nvis: s.nvis }));
  if (i === 1) { await toBox(); await c.shot(OUT + "/p47_live_390_zh_collapsed.png"); }
}
// 2) expand, no storage
await load("zh"); await expand(); const e1 = await st();
check("P47 live 390 zh 展开：11 链接可见/按钮收起/aria=true/高度增加", !e1.collapsed && e1.qlDisp === "flex" && e1.nvis === 11 && e1.btnText === "收起 ▴" && e1.aria === "true" && e1.h >= 430, JSON.stringify({ h: e1.h, nvis: e1.nvis }));
check("P47 live 展开后无任何记忆 key", e1.keys.length === 0, JSON.stringify(e1.keys));
await toBox(); await c.shot(OUT + "/p47_live_390_zh_expanded.png");
// 3) reload while expanded => collapsed
await load("zh"); const r1 = await st();
check("P47 live 展开后刷新→默认折叠", r1.collapsed && r1.nvis === 0 && r1.btnText === "展开 ▴" && r1.aria === "false", JSON.stringify({ h: r1.h }));
await toBox(); await c.shot(OUT + "/p47_live_390_zh_reload_collapsed.png");
// 4) language variants
for (const lang of ["en", "ar", "ru", "de"]) {
  await load(lang); const s = await st(); const before = s.btnText;
  await expand(); const s2 = await st();
  check(`P47 live 390 ${lang} 默认折叠→展开文案本地化`, s.collapsed && s.nvis === 0 && s.aria === "false" && s2.nvis === 11 && s2.aria === "true" && s2.btnText !== before && s2.btnText.length > 0, JSON.stringify({ before, after: s2.btnText }));
  await load(lang); const s3 = await st();
  check(`P47 live 390 ${lang} 刷新再次折叠`, s3.collapsed && s3.nvis === 0 && s3.btnText === before);
}
// 5) dark mobile
await c.media("dark"); await load("zh"); const dk = await st();
check("P47 live 390 深色默认折叠", dk.collapsed && dk.nvis === 0 && dk.btnText === "展开 ▴");
await toBox(); await c.shot(OUT + "/p47_live_390_zh_dark_collapsed.png");
await expand(); await toBox(); await c.shot(OUT + "/p47_live_390_zh_dark_expanded.png");
await c.media("light");
// 6) 320 narrow
await c.viewport(320, 700, true); await load("zh"); const n3 = await st();
check("P47 live 320 默认折叠无横溢", n3.collapsed && n3.nvis === 0 && n3.docW <= n3.iw + 1);
await expand(); const n4 = await st();
check("P47 live 320 展开 11 链接无横溢", n4.nvis === 11 && n4.docW <= n4.iw + 1 && n4.h >= 450);
// 7) desktop unchanged
for (const [w, h] of [[768, 1000], [1280, 1000], [1440, 900]]) {
  await c.viewport(w, h, false); await load("zh"); const d = await st();
  check(`P47 live ${w} 桌面：11 链接可见且按钮隐藏`, d.btnDisp === "none" && d.nvis === 11 && d.qlDisp === "flex" && d.h <= (w <= 800 ? 130 : 100), JSON.stringify({ h: d.h, nvis: d.nvis }));
}
await c.shot(OUT + "/p47_live_1280_zh_desktop.png");
check("P47 live 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 5)));
console.log(`P47 LIVE: ${pass}/${pass + fail} pass` + (fails.length ? `, fails: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);
