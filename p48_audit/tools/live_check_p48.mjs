// P48 live owner check: annual operating-cost history on the real production site.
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
    const ok = await c.ev("(function(){var d=document.getElementById('dash');return !!(d && !d.hidden && !d.classList.contains('loading') && document.querySelectorAll('#costYearMonths tr').length>=12);})()").catch(() => false);
    if (ok) break; await sleep(250);
  }
  await sleep(500);
}
const STATE = `(function(){
  var q=function(s){return document.querySelector(s)}, qa=function(s){return Array.from(document.querySelectorAll(s))};
  var tx=function(s){var e=q(s);return e?e.innerText.replace(/\\s+/g,' ').trim():null};
  var vis=function(sel){return qa(sel).filter(function(e){return e.getClientRects().length>0 && e.getBoundingClientRect().width>0}).length};
  var cy=document.getElementById('costYear'), cb=document.getElementById('costBreak'), oa=document.getElementById('costTitle');
  return {title:tx('#costYearTitle'), hint:tx('#costYearHint'), sel:document.getElementById('costYearMonth').value,
    opts:Array.from(document.getElementById('costYearMonth').options).map(function(o){return o.textContent}),
    statCount:qa('#costYearStats .ystat').length, kpis:qa('#costYearStats .ystat').map(function(e){return e.innerText.replace(/\\s+/g,' ').trim()}),
    monRows:qa('#costYearMonths tr').length, monNa:qa('#costYearMonths tr.na').length, monSel:qa('#costYearMonths tr.on').length,
    dayRows:qa('#costYearDays tr').length, dayTitle:tx('#costYearDetailTitle'),
    cstat:qa('#costStats .cstat').length, oldDays:qa('#costDays tr').length, oldBreak:qa('#costBreak tr').length,
    posAfterBreak: !!(cb && cb.compareDocumentPosition(cy) & Node.DOCUMENT_POSITION_FOLLOWING),
    posBeforeAudit: !!(cy.compareDocumentPosition(document.getElementById('auditReviewTitle')) & Node.DOCUMENT_POSITION_FOLLOWING),
    kpiCols:getComputedStyle(document.getElementById('costYearStats')).gridTemplateColumns.split(' ').length,
    monVisTh:vis('#costYearMonHead th'), dayVisTh:vis('#costYearDayHead th'),
    monMaxRight:Math.max.apply(null,qa('#costYearMonths').map(function(r){return r.getBoundingClientRect().right})),
    dayMaxRight:Math.max.apply(null,qa('#costYearDays').map(function(r){return r.getBoundingClientRect().right})),
    secRight:cy.getBoundingClientRect().right, docW:document.documentElement.scrollWidth, iw:innerWidth, dpr:devicePixelRatio
  };
})()`;
const newBlockText = `(function(){var ids=['costYearTitle','costYearHint','costYearPick','costYearCsvBtn','costYearMonTitle','costYearMonHead','costYearMonths','costYearStats','costYearDetailTitle','costYearDetailSub','costYearDayHead','costYearDays','costYearNote'];var t=ids.map(function(id){var e=document.getElementById(id);return e?e.innerText:''}).join(' ');return {cjk:/[\\u3400-\\u9fff]/.test(t),sample:t.replace(/\\s+/g,' ').slice(0,200)};})()`;
await c.viewport(1280, 1000, false); await c.media("light");
await c.nav(`${BASE}?lang=zh&_=${stamp}#k=${KEY}`); await sleep(800);
// The first load may show the passcode gate; reload with hash after the key is known.
await open("zh");
const zh = await c.ev(STATE);
check("P48 live owner zh: 年度块/4 KPI/12 月/11 占位/4 日", !!zh.title && zh.title.includes("年度成本追溯") && zh.statCount === 4 && zh.monRows === 12 && zh.monNa === 11 && zh.dayRows === 4, JSON.stringify({ title: zh.title, rows: zh.monRows }));
check("P48 live owner 旧成本面板保留（4 卡 / 4 日 / 6 行）", zh.cstat === 4 && zh.oldDays === 4 && zh.oldBreak === 6, JSON.stringify({ c: zh.cstat, d: zh.oldDays, b: zh.oldBreak }));
check("P48 live owner 新块位于成本构成之后、审核之前", zh.posAfterBreak && zh.posBeforeAudit);
check("P48 live owner 默认 all：13 选项 + 4 KPI", zh.sel === "all" && zh.opts.length === 13 && zh.kpis.length === 4 && zh.kpis[0].includes("¥"), JSON.stringify({ sel: zh.sel, opts: zh.opts.length, kpi: zh.kpis[0] }));
await c.ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()"); await sleep(250);
await c.shot(OUT + "/p48_live_owner_zh_1280.png");
// month select
await c.ev("(function(){var s=document.getElementById('costYearMonth'); s.value='2026-12'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(300);
const dec = await c.ev(STATE);
check("P48 live 选择 2026-12：月行高亮 / 标题 / 4 日", dec.sel === "2026-12" && dec.monSel === 1 && dec.dayTitle.includes("2026年12月") && dec.dayRows === 4, JSON.stringify({ sel: dec.sel, title: dec.dayTitle }));
await c.shot(OUT + "/p48_live_owner_zh_dec_1280.png");
// disabled Nov does nothing
await c.ev("(function(){var b=document.querySelector('#costYearMonths tr[data-month=\"2026-11\"] .ym-btn'); if(b) b.click(); return true;})()"); await sleep(200);
check("P48 live 禁用 2026-11 点击无效", (await c.ev("document.getElementById('costYearMonth').value")) === "2026-12");
// CSV via month block (all data 4 days)
await c.ev("(function(){window.__p48blob=null;window.__p48name='';var oc=URL.createObjectURL.bind(URL);URL.createObjectURL=function(b){window.__p48blob=b;return oc(b);};HTMLAnchorElement.prototype.click=function(){window.__p48name=this.download;};return true;})()");
await c.ev("document.getElementById('costYearCsvBtn').click(); true"); await sleep(300);
const csv = await c.ev("(async function(){var t=window.__p48blob?await window.__p48blob.text():'';var ls=t.replace(/^\\ufeff/,'').trim().split(/\\r?\\n/);return {name:window.__p48name,lines:ls.length,head:ls[0],first:ls[1],last:ls[ls.length-1]};})()");
check("P48 live CSV：near-year 文件 / 5 行 / 12-19→12-22", /^byevents-ops-costs-year-\d{4}-\d{2}-\d{2}\.csv$/.test(csv.name) && csv.lines === 5 && csv.first.startsWith("2026-12-19,") && csv.last.startsWith("2026-12-22,"), JSON.stringify(csv).slice(0, 300));
// EN / RU
await open("en"); const en = await c.ev(STATE); const enCjk = await c.ev(newBlockText);
check("P48 live EN：标题/提示本地化且新块无 CJK", /Annual cost history/.test(en.title || "") && /365/.test(en.hint || "") && enCjk.cjk === false, JSON.stringify({ title: en.title, cjk: enCjk.cjk }));
await c.ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()"); await sleep(200); await c.shot(OUT + "/p48_live_owner_en_1280.png");
await open("ru"); const ru = await c.ev(STATE); const ruCjk = await c.ev(newBlockText);
check("P48 live RU：标题/提示本地化且新块无 CJK", /История расходов за год/.test(ru.title || "") && /365/.test(ru.hint || "") && ruCjk.cjk === false, JSON.stringify({ title: ru.title, cjk: ruCjk.cjk }));
await c.ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()"); await sleep(200); await c.shot(OUT + "/p48_live_owner_ru_1280.png");
// mobile 390
await c.viewport(390, 844, true); await open("zh");
let m = await c.ev(STATE);
check("P48 live 390：2 列 KPI / 月日表各 4 列 / 无横溢", m.kpiCols === 2 && m.monVisTh === 4 && m.dayVisTh === 4 && m.docW <= m.iw + 1 && m.monMaxRight <= Math.ceil(m.secRight) + 1 && m.dayMaxRight <= Math.ceil(m.secRight) + 1, JSON.stringify({ kpiCols: m.kpiCols, mth: m.monVisTh, dth: m.dayVisTh, docW: m.docW, iw: m.iw }));
await c.ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-12)); return true;})()"); await sleep(250); await c.shot(OUT + "/p48_live_owner_zh_390.png");
await c.ev("(function(){var s=document.getElementById('costYearMonth'); s.value='2026-12'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(300);
m = await c.ev(STATE);
check("P48 live 390 选择 2026-12 生效且无横溢", m.sel === "2026-12" && m.monSel === 1 && m.dayRows === 4 && m.docW <= m.iw + 1, JSON.stringify({ sel: m.sel, rows: m.dayRows }));
// 320
await c.viewport(320, 700, true); await open("zh"); const n = await c.ev(STATE);
check("P48 live 320：无横溢", n.docW <= n.iw + 1 && n.statCount === 4 && n.monRows === 12, JSON.stringify({ docW: n.docW, iw: n.iw }));
check("P48 live 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
console.log(`P48 LIVE: ${pass}/${pass + fail} pass` + (fails.length ? `, fails: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);
