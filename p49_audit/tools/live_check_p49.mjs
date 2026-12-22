// P49 live owner check: historical visitors restored (legacy days keep UV), rolling refresh values live.
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const OUT = "p12_audit/shots_live"; fs.mkdirSync(OUT, { recursive: true });
const KEY = "byv_KjVHdKGeaahQy3Jba5AD";
const BASE = "https://byhd1.github.io/e/owner-b159195d.html";
let pass = 0, fail = 0; const fails = [];
const check = (n, ok, x = "") => { if (ok) { pass++; console.log("PASS", n, x); } else { fail++; fails.push(n); console.log("FAIL", n, x); } };
const c = await connect(); const stamp = Date.now();
async function open(lang) {
  await c.nav(`${BASE}?lang=${lang}&_=${stamp}#k=${KEY}`);
  for (let i = 0; i < 120; i++) {
    const ok = await c.ev("(function(){var d=document.getElementById('dash');return !!(d && !d.hidden && !d.classList.contains('loading') && document.querySelectorAll('#dailyBody tr').length>=5);})()").catch(() => false);
    if (ok) break; await sleep(250);
  }
  await sleep(500);
}
const STATE = `(function(){
  var q=function(s){return document.querySelector(s)}, qa=function(s){return Array.from(document.querySelectorAll(s))};
  var tx=function(s){var e=q(s);return e?e.innerText.replace(/\\s+/g,' ').trim():null};
  var rows=qa('#dailyBody tr').map(function(tr){return Array.from(tr.children).map(function(td){return td.innerText.replace(/\\s+/g,' ').trim()})});
  var panel=document.getElementById('dailyPanel');
  return {title:tx('#dailyTitle'), updated:tx('#dailyUpdated'), rows:rows,
    pvSum:tx('#dailyPvSum'), avg:tx('#dailyAvg'), peak:tx('#dailyPeak'), peakDate:tx('#dailyPeakDate'), uvSum:tx('#dailyUvSum'),
    note:tx('#dailyRangeNote'), audit:tx('#metricAudit'), heading:tx('.daily-table thead'),
    panelRight:panel?Math.round(panel.getBoundingClientRect().right):0,
    docW:document.documentElement.scrollWidth, iw:innerWidth, dpr:devicePixelRatio,
    panelText:panel?panel.innerText.replace(/\\s+/g,' ').trim():''};
})()`;
const ROW = (s) => s.rows.find(r => r[0] && r[0].startsWith("2026-12-19")) || null;
await c.viewport(1280, 1000, false); await c.media("light");
await open("zh");
const zh = await c.ev(STATE);
check("P49 live zh 每日历史：5 天（旧会话日保留）", zh.rows.length === 5, JSON.stringify(zh.rows.map(r => r[0])));
check("P49 live 12-23 今天 1/1", zh.rows[0][0].includes("2026-12-23") && zh.rows[0][1] === "1" && zh.rows[0][2] === "1", JSON.stringify(zh.rows[0]));
check("P49 live 12-22 = 56/10", zh.rows[1][0].includes("2026-12-22") && zh.rows[1][1] === "56" && zh.rows[1][2] === "10", JSON.stringify(zh.rows[1]));
check("P49 live 12-21 终值 = 11/10（不再停旧值）", zh.rows[2][0].includes("2026-12-21") && zh.rows[2][1] === "11" && zh.rows[2][2] === "10", JSON.stringify(zh.rows[2]));
check("P49 live 12-20 旧会话天：PV — + 旧会话 80，UV 19 可见", zh.rows[3][0].includes("2026-12-20") && zh.rows[3][1].includes("—") && zh.rows[3][1].includes("旧会话 80") && zh.rows[3][2] === "19", JSON.stringify(zh.rows[3]));
check("P49 live 12-19 旧会话天：PV — + 旧会话 6，UV 5 可见", zh.rows[4][0].includes("2026-12-19") && zh.rows[4][1].includes("—") && zh.rows[4][1].includes("旧会话 6") && zh.rows[4][2] === "5", JSON.stringify(zh.rows[4]));
check("P49 live KPI：68 / 22.7 / 56(2026-12-22) / 45 / 5 天", zh.pvSum === "68" && zh.avg === "22.7" && zh.peak === "56" && zh.peakDate === "2026-12-22" && zh.uvSum === "45" && zh.note === "5 天有记录", JSON.stringify([zh.pvSum, zh.avg, zh.peak, zh.peakDate, zh.uvSum, zh.note]));
check("P49 live 旧口径自检仍显示 141/140/+1", /逐日会话合计 141/.test(zh.audit || "") && /原始 pv-total 140/.test(zh.audit || "") && /差 \+1/.test(zh.audit || ""), (zh.audit || "").slice(0, 120));
await c.ev("(function(){var e=document.getElementById('dailyPanel'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()"); await sleep(300);
await c.shot(OUT + "/p49_live_owner_zh_1280.png");
await c.ev("(function(){var b=document.querySelector('#dailyRanges .range[data-days=\"7\"]'); if(b) b.click(); return true;})()"); await sleep(300);
const z7 = await c.ev(STATE);
check("P49 live 近 7 天：仍 5 天记录/合计 68/UV 45", z7.rows.length === 5 && z7.pvSum === "68" && z7.uvSum === "45", JSON.stringify([z7.rows.length, z7.pvSum, z7.uvSum]));
await c.ev("(function(){var b=document.querySelector('#dailyRanges .range[data-days=\"all\"]'); if(b) b.click(); return true;})()"); await sleep(250);
await open("en"); const en = await c.ev(STATE);
check("P49 live EN：旧会话仍计入 UV 且显示 Legacy sessions", en.rows.length === 5 && /Legacy sessions: 80/.test(en.panelText) && /Legacy sessions: 6/.test(en.panelText) && en.uvSum === "45" && en.pvSum === "68", JSON.stringify([en.rows.length, en.pvSum, en.uvSum]));
check("P49 live EN 区域无 CJK", !/[\u3400-\u9fff]/.test(en.panelText));
await open("ru"); const ru = await c.ev(STATE);
check("P49 live RU：旧会话仍计入 UV 且显示 Старые сессии", ru.rows.length === 5 && /Старые сессии: 80/.test(ru.panelText) && /Старые сессии: 6/.test(ru.panelText) && ru.uvSum === "45" && ru.pvSum === "68", JSON.stringify([ru.rows.length, ru.pvSum, ru.uvSum]));
check("P49 live RU 区域无 CJK", !/[\u3400-\u9fff]/.test(ru.panelText));
await c.viewport(390, 844, true); await open("zh"); const m = await c.ev(STATE);
check("P49 live 390：5 行/旧会话 80+6 可见/无横溢", m.rows.length === 5 && m.rows[3][1].includes("旧会话 80") && m.rows[4][1].includes("旧会话 6") && m.docW <= m.iw + 1 && m.panelRight <= Math.ceil(m.iw) + 1, JSON.stringify({ docW: m.docW, iw: m.iw, pr: m.panelRight }));
await c.ev("(function(){var e=document.getElementById('dailyPanel'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-12)); return true;})()"); await sleep(300);
await c.shot(OUT + "/p49_live_owner_zh_390.png");
check("P49 live 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
console.log(`P49 LIVE: ${pass}/${pass + fail} pass` + (fails.length ? `, fails: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);
