// P48 owner 统计页：运营成本可追溯一年（近 365 天 / 近 12 个月 / 月度 + 逐日 / CSV）
import fs from "node:fs";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const OWNER = ACC.filename, KEY = ACC.key;
// 账本逐日增长，年度块断言从 docs/ops-costs.json 动态取值（P49 后已 5 天，跨日还会增加）
const COST = JSON.parse(fs.readFileSync("docs/ops-costs.json", "utf-8"));
const NDAYS = COST.days.length;
const FIRST = COST.days[0].date;
const LAST = COST.days[NDAYS - 1].date;
const NMONTHS = new Set(COST.days.map((d) => d.date.slice(0, 7))).size;
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find((t) => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0;
const pending = new Map();
const errs = [];
let reqs = [];
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Network.requestWillBeSent") reqs.push(m.params.request.url);
  if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 160));
};
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception || r.result.exceptionDetails.text));
  return r.result?.result?.value;
};
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable");
await send("Network.setCacheDisabled", { cacheDisabled: true });
errs.length = 0;

const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : ""));
}
async function shot(name) {
  const r = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync("p48_audit/shots/" + name, Buffer.from(r.result.data, "base64"));
}
async function open(lang) {
  await send("Page.navigate", { url: "http://127.0.0.1:8765/" + OWNER + "?p48=" + Date.now() + "&lang=" + lang + "#k=" + encodeURIComponent(KEY) });
  for (let i = 0; i < 120; i++) {
    const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('#costYearMonths tr').length>=12&&document.querySelectorAll('#costBreak tr').length>=6;})()").catch(() => false);
    if (ok) break;
    await sleep(200);
  }
  await sleep(450);
}
const STATE = `(function(){
  var q=function(s){return document.querySelector(s)}, qa=function(s){return Array.from(document.querySelectorAll(s))};
  var txt=function(s){var e=q(s);return e?e.innerText.replace(/\\s+/g,' ').trim():null};
  var all=['costYearTitle','costYearHint','costYearPick','costYearCsvBtn','costYearMonTitle','costYearMonHead','costYearMonths','costYearStats','costYearDetailTitle','costYearDetailSub','costYearDayHead','costYearDays','costYearNote'].map(function(id){var e=document.getElementById(id);return e?e.innerText:''}).join(' ');
  var vis=function(sel){return qa(sel).filter(function(e){return getComputedStyle(e).display!=='none'}).length};
  return {title:txt('#costYearTitle'), hint:txt('#costYearHint'), sel:document.getElementById('costYearMonth').value,
    optN:document.getElementById('costYearMonth').options.length,
    opt0:document.getElementById('costYearMonth').options[0].textContent,
    opts:Array.from(document.getElementById('costYearMonth').options).map(function(o){return o.textContent}),
    statN:qa('#costYearStats .ystat').length, kpis:qa('#costYearStats .ystat').map(function(e){return e.innerText.replace(/\\s+/g,' ').trim()}),
    monRows:qa('#costYearMonths tr').length, monNa:qa('#costYearMonths tr.na').length, monSel:qa('#costYearMonths tr.on').length,
    decRow:(function(){var r=q('#costYearMonths tr[data-month="2026-12"]');return r?r.innerText.replace(/\\s+/g,' ').trim():''})(),
    monHeadN:vis('#costYearMonHead th'), dayHeadN:vis('#costYearDayHead th'),
    dayRows:qa('#costYearDays tr').length, dayTitle:txt('#costYearDetailTitle'), daySub:txt('#costYearDetailSub'),
    firstDay:(function(){var a=qa('#costYearDays tr');return a.length?a[0].innerText.replace(/\\s+/g,' ').trim():''})(),
    firstMon:(function(){var a=qa('#costYearMonths tr');return a.length?a[0].innerText.replace(/\\s+/g,' ').trim():''})(),
    lastMon:(function(){var a=qa('#costYearMonths tr');return a.length?a[a.length-1].innerText.replace(/\\s+/g,' ').trim():''})(),
    cstat:qa('#costStats .cstat').length, oldDays:qa('#costDays tr').length, oldBreak:qa('#costBreak tr').length,
    oldCsv:!!q('#costCsvBtn'), hintOld:txt('#costRangeHint'),
    monOver:q('#costYearMonths').scrollWidth-q('#costYearMonths').clientWidth,
    dayOver:q('#costYearDays').scrollWidth-q('#costYearDays').clientWidth,
    costScrollOver:q('#costYearMonths').parentElement.scrollWidth-q('#costYearMonths').parentElement.clientWidth,
    docW:document.documentElement.scrollWidth, iw:innerWidth,
    hasCJK:/[\\u3400-\\u9fff]/.test(all), blockText:all.replace(/\\s+/g,' ').slice(0,500),
    linkCJK:/[\\u3400-\\u9fff]/.test((q('#costYearMonths')?.innerText||'')+(q('#costYearDays')?.innerText||''))};
})()`;

await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1050, deviceScaleFactor: 1, mobile: false });
await send("Emulation.setTouchEmulationEnabled", { enabled: false });
await send("Emulation.setEmulatedMedia", { media: "", features: [{ name: "prefers-color-scheme", value: "light" }] });
await open("zh");
const zh = await ev(STATE);
check("P48 旧成本面板保留：4 卡 / 日明细 / 6 行构成 / CSV / 提示",
  zh.cstat === 4 && zh.oldDays >= 4 && zh.oldBreak === 6 && zh.oldCsv && /保留/.test(zh.hintOld || ""),
  JSON.stringify({ cstat: zh.cstat, days: zh.oldDays, brk: zh.oldBreak }));
const pos = await ev("(function(){var b=document.getElementById('costBreak'),y=document.getElementById('costYear'),a=document.getElementById('auditReviewTitle');return {after:!!(b.compareDocumentPosition(y)&Node.DOCUMENT_POSITION_FOLLOWING), before:!!(y.compareDocumentPosition(a)&Node.DOCUMENT_POSITION_FOLLOWING)};})()");
check("P48 年度块位于成本区之后、人工审核之前", pos.after && pos.before, JSON.stringify(pos));
check("P48 默认：近 365 天（全部）/ 12 个月 / 4 个 KPI / 开始前月份占位",
  zh.sel === "all" && zh.optN === 13 && zh.monRows === 12 && zh.monNa >= 10 && zh.monNa <= 11 && zh.statN === 4 &&
  /年度成本追溯/.test(zh.title || "") && /365 天窗口/.test(zh.hint || "") && /账本始于 2026-12-19/.test(zh.hint || "") &&
  zh.kpis.length === 4 && zh.kpis.slice(0, 3).every((x) => /¥\d+\.\d\d/.test(x)) && new RegExp(NDAYS + " 天").test(zh.kpis[3] || "") && /(^2026年12月|^2027年1月)/.test(zh.firstMon) && /—/.test(zh.lastMon),
  JSON.stringify({ sel: zh.sel, optN: zh.optN, monRows: zh.monRows, monNa: zh.monNa, statN: zh.statN, title: zh.title, hint: zh.hint, firstMon: zh.firstMon, lastMon: zh.lastMon, kpis: zh.kpis }));
check("P48 逐日明细默认含全部有记录天（最新日首行）", zh.dayRows >= NDAYS && (zh.firstDay || "").startsWith(LAST), JSON.stringify({ rows: zh.dayRows, first: zh.firstDay, want: LAST }));

await ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()");
await sleep(250);
await shot("p48_cdp_1280_zh.png");

// 选月
await ev("(function(){var s=document.getElementById('costYearMonth'); s.value='2026-12'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()");
await sleep(250);
const dec = await ev(STATE);
check("P48 选择 2026-12：月行高亮 / KPI 切为所选月份 / 标题与日表更新",
  dec.sel === "2026-12" && dec.monSel === 1 && /所选月份合计/.test(dec.kpis[0] || "") && /2026年12月 · 每日记录/.test(dec.dayTitle || "") && dec.dayRows >= NDAYS,
  JSON.stringify({ sel: dec.sel, on: dec.monSel, title: dec.dayTitle }));
await shot("p48_cdp_1280_zh_dec.png");

await ev("(function(){var b=document.querySelector('#costYearMonths tr[data-month=\"2026-11\"] .ym-btn'); if(b) b.click(); return true;})()");
await sleep(200);
check("P48 未开始月份（2026-11）禁用，点击不改变选择", (await ev("document.getElementById('costYearMonth').value")) === "2026-12");

await ev("(function(){var s=document.getElementById('costYearMonth'); s.value='all'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()");
await sleep(200);
await ev("(function(){var b=document.querySelector('#costYearMonths tr[data-month=\"2026-12\"] .ym-btn'); if(b) b.click(); return true;})()");
await sleep(200);
const viaRow = await ev("({sel:document.getElementById('costYearMonth').value,on:document.querySelectorAll('#costYearMonths tr.on').length})");
check("P48 点击月表行按钮等价于选择月份", viaRow.sel === "2026-12" && viaRow.on === 1, JSON.stringify(viaRow));

// CSV（选全部后；仅窗口内日，升序，表头沿用旧 CSV）
await ev("(function(){var s=document.getElementById('costYearMonth'); s.value='all'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()");
await sleep(200);
const beforeCsv = await ev(STATE);
await ev("(function(){window.__p48blob=null;window.__p48name='';var oc=URL.createObjectURL.bind(URL);URL.createObjectURL=function(b){window.__p48blob=b;return oc(b);};HTMLAnchorElement.prototype.click=function(){window.__p48name=this.download;};return true;})()");
await ev("document.getElementById('costYearCsvBtn').click(); true");
await sleep(300);
const csv = await ev("(async function(){var t=window.__p48blob?await window.__p48blob.text():'';var ls=t.replace(/^\\ufeff/,'').trim().split(/\\r?\\n/);return {name:window.__p48name,lines:ls.length,head:ls[0],first:ls[1],last:ls[ls.length-1]};})()");
const firstDate = (beforeCsv.firstDay || "").split(" ")[0];
check("P48 近一年 CSV：只导 365 天窗口（表头+全部窗口天）、文件名/表头/顺序正确",
  csv.lines === beforeCsv.dayRows + 1 && /^byevents-ops-costs-year-\d{4}-\d\d-\d\d\.csv$/.test(csv.name || "") &&
  /^date,total_cny,deepseek_cny/.test(csv.head || "") && (csv.first || "").startsWith(FIRST) && (csv.last || "").startsWith(firstDate),
  JSON.stringify({ name: csv.name, lines: csv.lines, first: csv.first, last: csv.last }));
check("P48 桌面 1280 无横向溢出", zh.docW <= 1281, `docW=${zh.docW}`);

// EN
await open("en");
const en = await ev(STATE);
check("P48 EN：标题/提示/表头/KPI 本地化且无中文残留",
  /Annual cost history/.test(en.title || "") && /Last 365 days/.test(en.hint || "") && en.kpis.some((x) => new RegExp("Months covered: " + NMONTHS).test(x)) &&
  en.optN === 13 && en.monRows === 12 && !en.linkCJK && !en.hasCJK,
  JSON.stringify({ title: en.title, kpi: en.kpis[3], cjk: en.hasCJK }));
await ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()");
await sleep(200); await shot("p48_cdp_1280_en.png");

// RU
await open("ru");
const ru = await ev(STATE);
check("P48 RU：标题/提示/KPI 本地化且无中文残留",
  /История расходов за год/.test(ru.title || "") && /Окно 365 дней/.test(ru.hint || "") && ru.kpis.some((x) => new RegExp("Месяцев с записями: " + NMONTHS).test(x)) &&
  ru.optN === 13 && ru.monRows === 12 && !ru.linkCJK && !ru.hasCJK,
  JSON.stringify({ title: ru.title, kpi: ru.kpis[3], cjk: ru.hasCJK }));
await ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()");
await sleep(200); await shot("p48_cdp_1280_ru.png");

// 390 手机
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
await open("zh");
const m = await ev(STATE);
const ystatRow = await ev("(function(){var a=Array.from(document.querySelectorAll('#costYearStats .ystat')); return a.length>=2 ? Math.round(a[0].getBoundingClientRect().top)===Math.round(a[1].getBoundingClientRect().top) : false;})()");
check("P48 390：2 列 KPI、月/日表各 4 列可见、表无横向溢出、页面无横溢",
  m.statN === 4 && ystatRow && m.monHeadN === 4 && m.dayHeadN === 4 && m.monOver <= 1 && m.dayOver <= 1 && m.costScrollOver <= 1 && m.docW <= 391,
  JSON.stringify({ ystatRow, monHeadN: m.monHeadN, dayHeadN: m.dayHeadN, monOver: m.monOver, docW: m.docW }));
await ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-12)); return true;})()");
await sleep(250); await shot("p48_cdp_390_zh.png");
await ev("(function(){var s=document.getElementById('costYearMonth'); s.value='2026-12'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()");
await sleep(250);
const md = await ev(STATE);
check("P48 390 选月可用且仍无横溢", md.sel === "2026-12" && md.monSel === 1 && md.dayRows >= NDAYS && md.docW <= 391, JSON.stringify({ sel: md.sel, rows: md.dayRows, docW: md.docW }));
await ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-12)); return true;})()");
await sleep(200); await shot("p48_cdp_390_zh_dec.png");

// 320
await send("Emulation.setDeviceMetricsOverride", { width: 320, height: 720, deviceScaleFactor: 2, mobile: true });
await open("zh");
const p320 = await ev(STATE);
check("P48 320 极窄：无页面/表横溢，月表仍 4 列", p320.docW <= 321 && p320.monOver <= 1 && p320.monHeadN === 4, JSON.stringify({ docW: p320.docW, over: p320.monOver }));

check("P48 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter((r) => r.ok).length;
console.log(`\n==== P48 CDP ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) process.exit(1);
ws.close(); process.exit(0);
