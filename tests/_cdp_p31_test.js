// P31 · 统计页「每日浏览历史」CDP 测试：逐日 PV/UV 明细、KPI、较前日、筛选、CSV、三语、390 手机
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const ARCH = JSON.parse(fs.readFileSync("docs/pageviews-history.json", "utf-8"));
const BASE = "http://127.0.0.1:8765/owner-b159195d.html";
const TODAY = new Date(Date.now() + 3 * 3600e3).toISOString().slice(0, 10);
const VS = ARCH.views_since || "2026-12-21";
const vDays = (ARCH.days || []).filter(d => d.date >= VS).map(d => d.date);
if (!vDays.includes(TODAY)) vDays.unshift(TODAY);
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = []; let reqs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Network.requestWillBeSent") reqs.push(m.params.request.url); if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 200)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception || r.result.exceptionDetails)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
async function scrollDaily(off = 16) { await ev("window.scrollTo(0, Math.max(0, document.getElementById('dailyPanel').getBoundingClientRect().top + window.scrollY - " + off + ")); true"); await sleep(350); }
async function waitReady(lang) {
  for (let i = 0; i < 140; i++) {
    const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&!document.getElementById('reload').disabled&&document.querySelectorAll('#dailyBody tr').length>=1&&document.querySelectorAll('#costDays tr').length>=2;})()").catch(() => false);
    if (ok && (!lang || (await ev("document.documentElement.lang")).startsWith(lang))) return true;
    await sleep(200);
  }
  return false;
}
const dailyDom = async () => ev("(function(){var panel=document.getElementById('dailyPanel');var rows=Array.from(document.querySelectorAll('#dailyBody tr')).map(function(tr){var tc=tr.querySelector('.dname b');return {date:tc?tc.textContent:'',dname:tr.querySelector('.dname').innerText.replace(/\\s+/g,' ').trim(),dow:(tr.querySelector('.dow')||{}).textContent||'',badge:(tr.querySelector('.dname em')||{}).textContent||'',pv:+(tr.querySelector('.pvcell b')||{}).textContent||0,pvTxt:(tr.querySelector('.pvcell b')||{}).textContent||'',legacy:(tr.querySelector('.oldnote')||{}).textContent||'',uv:+((tr.querySelector('.uvcell')||{}).textContent||'0').replace(/,/g,''),ratio:(tr.querySelector('.ratiocell')||{}).textContent||'',delta:(tr.querySelector('.delta')||{}).textContent||'',deltaCls:(tr.querySelector('.delta')||{}).className||'',today:tr.classList.contains('today-row'),bar:!!tr.querySelector('.pbar'),barW:((tr.querySelector('.pbar i')||{}).style||{}).width||''};});var bad=[];if(panel){var w=document.createTreeWalker(panel,NodeFilter.SHOW_TEXT,null),x;while(x=w.nextNode()){if(x.parentElement&&x.parentElement.closest('script,style'))continue;if(/[\\u3400-\\u9fff]/.test(x.nodeValue))bad.push(x.nodeValue.trim().slice(0,50));}panel.querySelectorAll('[aria-label],[title],[placeholder]').forEach(function(e){['aria-label','title','placeholder'].forEach(function(a){if(e.getAttribute(a)&&/[\\u3400-\\u9fff]/.test(e.getAttribute(a)))bad.push(a+'='+e.getAttribute(a));});});}return {title:document.getElementById('dailyTitle').textContent,sub:document.getElementById('dailySub').textContent,rows:rows,kpis:{pv:document.getElementById('dailyPvSum').textContent,avg:document.getElementById('dailyAvg').textContent,peak:document.getElementById('dailyPeak').textContent,peakDate:document.getElementById('dailyPeakDate').textContent,uv:document.getElementById('dailyUvSum').textContent},note:document.getElementById('dailyRangeNote').textContent,updated:document.getElementById('dailyUpdated').textContent,ranges:Array.from(document.querySelectorAll('#dailyRanges .range')).map(function(b){return {d:b.getAttribute('data-days'),on:b.classList.contains('on'),pressed:b.getAttribute('aria-pressed'),text:b.textContent};}),heads:Array.from(document.querySelectorAll('.daily-table thead th')).map(function(th){return th.textContent;}),bad:bad,lang:document.documentElement.lang,iw:innerWidth,docW:document.documentElement.scrollWidth,panelTop:Math.round(panel.getBoundingClientRect().top+scrollY),chartTop:Math.round(document.getElementById('chartTitle').getBoundingClientRect().top+scrollY),geoT:Math.round(document.getElementById('geoTitle').getBoundingClientRect().top+scrollY),tableW:Math.round(document.querySelector('.daily-table').getBoundingClientRect().width),wrapW:Math.round(document.querySelector('.daily-wrap').getBoundingClientRect().width),visCols:Array.from(document.querySelectorAll('.daily-table thead th')).filter(function(th){return getComputedStyle(th).display!=='none';}).map(function(th){return th.textContent;}),gridCols:getComputedStyle(document.getElementById('stats')).gridTemplateColumns.split(' ').length};})()");
function expectedDelta(rows, i) { // rows are newest-first; only compare adjacent new-metric days
  const cur = rows[i]; const older = rows[i + 1]; if (!older || cur.pvTxt === "—" || older.pvTxt === "—") return "—";
  const d = cur.pv - older.pv; return d > 0 ? "▲ +" + d : d < 0 ? "▼ −" + Math.abs(d) : "0";
}
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
// clean & pre-auth (zh)
await send("Page.navigate", { url: BASE + "?p31boot=" + Date.now() }); await sleep(1100);
await ev("localStorage.clear(); localStorage.setItem('p12owner'," + JSON.stringify(ACC.key) + "); localStorage.setItem('p12lang','zh'); true");
reqs = []; errs.length = 0;
await send("Page.navigate", { url: BASE + "?p31=zh&t=" + Date.now() }); await sleep(1800);
let ready = await waitReady("zh"); await sleep(500);
check("P33 中文看板加载完成（5 个实时 Abacus 只读请求，无 /hit）", ready && reqs.filter(u => u.includes("abacus.jasoncameron.dev/get/")).length >= 5 && reqs.filter(u => u.includes("abacus.jasoncameron.com/hit/") || u.includes("abacus.jasoncameron.dev/hit/")).length === 0, "ready=" + ready + " get=" + reqs.filter(u => u.includes("/get/")).length);

let zh = await dailyDom();
// 1) position: after chart & before geo
check("P31 每日历史位于「浏览趋势」之后、「地区浏览」之前", zh.chartTop < zh.panelTop && zh.panelTop < zh.geoT, `chart=${zh.chartTop} daily=${zh.panelTop} geo=${zh.geoT}`);
check("P33 中文标题/副标题/表头/5 个日区间（页面打开新口径）", zh.title === "每日浏览历史" && zh.sub.indexOf("逐日记录页面打开（PV，新口径自 " + VS + " 起）") === 0 && zh.heads.join("|") === "日期|页面打开（PV）|访客（UV）|打开/访客|较前日" && zh.ranges.map(r => r.d).join(",") === "7,30,90,all" && zh.ranges[3].on && zh.ranges[3].pressed === "true", JSON.stringify(zh.heads) + " / " + JSON.stringify(zh.ranges.map(r => r.d + ":" + r.on)));
// 2) rows: daily archive values + today live row
const archMap = Object.fromEntries((ARCH.days || []).map(d => [d.date, d]));
const rows = zh.rows;
const allDays = (ARCH.days || []).map(d => d.date); if (!allDays.includes(TODAY)) allDays.unshift(TODAY);
const pvRows = rows.filter(r => r.pvTxt !== "—");
check("P49 每日历史包含全部归档天（日期倒序、含今日与旧会话天）", rows.length === allDays.length && rows.map(r => r.date).join(",") === allDays.slice().sort().reverse().join(",") && rows.every((r, i) => i === 0 || rows[i - 1].date > r.date) && (!ARCH.started || rows.every(r => r.date >= ARCH.started)) && rows[0].date === TODAY && rows[0].today && rows[0].badge === "今天" && /^周[日一二三四五六]$/.test(rows[0].dow), JSON.stringify(rows.map(r => [r.date, r.pvTxt, r.legacy, r.uv])) + " vs " + JSON.stringify(allDays));
let archOk = true, legacyOk = true; rows.forEach(r => { if (r.date === TODAY) return; const a = archMap[r.date]; if (!a) { archOk = false; return; } if (r.date >= VS) { if (r.pvTxt !== String(a.views == null ? 0 : a.views) || r.uv !== a.uv || r.legacy) archOk = false; } else { if (r.pvTxt !== "—") archOk = false; if (r.legacy !== "旧会话 " + (a.pv == null ? 0 : a.pv)) legacyOk = false; if (r.uv !== a.uv) archOk = false; } });
check("P49 历史行：新口径天 PV/UV 与归档一致；旧天显示 — 与旧会话数；今日实时", archOk && legacyOk && rows[0].pv >= 0 && rows[0].uv >= 0, "today=" + rows[0].pv + "/" + rows[0].uv + " legacy=" + rows.filter(r => r.legacy).map(r => r.legacy).join(","));
// ratio / delta / pbar
let mathOk = true; rows.forEach((r, i) => { const hasPv = r.pvTxt !== "—"; const expRatio = hasPv && r.uv ? (r.pv / r.uv).toFixed(1) + "×" : "—"; if (r.ratio !== expRatio) mathOk = false; if (r.delta !== expectedDelta(rows, i)) mathOk = false; if (hasPv && r.pv > 0 && !r.bar) mathOk = false; if (!hasPv && r.bar) mathOk = false; });
check("P49 打开/访客比、较前日（仅相邻新口径天可比）、PV 强度条逐行计算正确", mathOk, rows.map(r => `${r.date} ${r.pvTxt}/${r.uv} ${r.ratio} ${r.delta} ${r.deltaCls}`).join(" | "));
// KPI
const sumPv = pvRows.reduce((s, r) => s + r.pv, 0), sumUv = rows.reduce((s, r) => s + r.uv, 0);
let peak = { pv: -1, date: "" }; pvRows.slice().reverse().forEach(r => { if (!peak.date || r.pv > peak.pv) peak = { pv: r.pv, date: r.date }; });
const expAvg = (sumPv / pvRows.length).toFixed(1);
check("P49 KPI 与明细一致：PV 合计/日均/单日最高（仅新口径天）；访客合计含全部天；N 天有记录", +zh.kpis.pv.replace(/,/g, "") === sumPv && zh.kpis.avg === expAvg && +zh.kpis.peak.replace(/,/g, "") === peak.pv && zh.kpis.peakDate === peak.date && +zh.kpis.uv.replace(/,/g, "") === sumUv && zh.note === rows.length + " 天有记录", JSON.stringify(zh.kpis) + " note=" + zh.note + " exp=" + JSON.stringify({ sumPv, sumUv, expAvg, peak }));
check("P31 归档更新时间与来源说明已显示", zh.updated.indexOf("归档更新 ") === 0 && /UTC$/.test(zh.updated) && zh.sub.indexOf("全部历史保留") > 0, zh.updated);
// 3) filter 7 days + persistence; chart range independent (default 30)
await ev("document.querySelector('#dailyRanges .range[data-days=\"7\"]').click(); true"); await sleep(350);
let f7 = await ev("({on:Array.from(document.querySelectorAll('#dailyRanges .range.on')).map(function(b){return b.getAttribute('data-days');}),stored:localStorage.getItem('p12dailyRange'),rows:document.querySelectorAll('#dailyBody tr').length,note:document.getElementById('dailyRangeNote').textContent,chartOn:Array.from(document.querySelectorAll('#ranges .range.on')).map(function(b){return b.getAttribute('data-range');})})");
check("P31 切「近 7 天」：选中/aria 同步、写入 localStorage、只显示窗口内记录、不改趋势图区间（30 天）", f7.on.join(",") === "7" && f7.stored === "7" && f7.rows === Math.min(7, rows.length) && f7.note === Math.min(7, rows.length) + " 天有记录" && f7.chartOn.join(",") === "30", JSON.stringify(f7));
await send("Page.navigate", { url: BASE + "?p31=zh&r=7&t=" + Date.now() }); await sleep(1600); await waitReady("zh"); await sleep(350);
let f7r = await ev("({on:Array.from(document.querySelectorAll('#dailyRanges .range.on')).map(function(b){return b.getAttribute('data-days');}),stored:localStorage.getItem('p12dailyRange'),rows:document.querySelectorAll('#dailyBody tr').length})");
check("P31 刷新后仍记住每日区间「7」；趋势图仍为 30 天", f7r.on.join(",") === "7" && f7r.stored === "7" && f7r.rows === Math.min(7, rows.length), JSON.stringify(f7r));
await ev("document.querySelector('#dailyRanges .range[data-days=\"30\"]').click(); true"); await sleep(200);
await ev("document.querySelector('#dailyRanges .range[data-days=\"90\"]').click(); true"); await sleep(200);
let f90 = await ev("({on:Array.from(document.querySelectorAll('#dailyRanges .range.on')).map(function(b){return b.getAttribute('data-days');}),pressed:Array.from(document.querySelectorAll('#dailyRanges .range')).map(function(b){return b.getAttribute('aria-pressed');}),stored:localStorage.getItem('p12dailyRange')})");
check("P31 近 30 / 近 90 切换正常，选中与 aria-pressed 唯一", f90.on.join(",") === "90" && f90.pressed.join(",") === "false,false,true,false" && f90.stored === "90", JSON.stringify(f90));
// 4) CSV export (capture Blob + filename)
const csvInfo = await ev("(async function(){var orig=URL.createObjectURL, origClick=HTMLAnchorElement.prototype.click;var got={};URL.createObjectURL=function(b){got.blob=b;return 'blob:p33';};HTMLAnchorElement.prototype.click=function(){got.name=this.download;got.href=this.href;};document.getElementById('dailyCsvBtn').click();await new Promise(function(r){setTimeout(r,120);});URL.createObjectURL=orig;HTMLAnchorElement.prototype.click=origClick;var text=got.blob?await got.blob.text():'';return {name:got.name||'',head:text.slice(0,80),lines:text.trim().split(/\\r?\\n/).length,hasNew:/date,views,sessions,uv/.test(text),hasOld:/sessions/.test(text)&&/uv/.test(text)};})()");
check("P33 下载每日 CSV：文件名/新表头/逐日行数（保留旧口径 sessions 列）/包含 views 与 UV", /^byevents-pageviews-\d{4}-\d{2}-\d{2}\.csv$/.test(csvInfo.name) && /date,views,sessions,uv,timezone,note/.test(csvInfo.head) && csvInfo.lines === (ARCH.days || []).length + 1 && csvInfo.hasNew && csvInfo.hasOld, JSON.stringify(csvInfo));
// reset dailyRange to all and capture zh screenshot
await ev("document.querySelector('#dailyRanges .range[data-days=\"all\"]').click(); true"); await sleep(250);
await scrollDaily(14); await shot("p31_daily_zh_1280.png");
// 5) EN
await ev("document.querySelector('#langSw button[data-lang=en]').click(); true"); await sleep(1700); await waitReady("en"); await sleep(450);
let en = await dailyDom();
check("P33 英语：标题/表头/说明/日期徽标全部本地化，面板内无中文残留", en.lang === "en" && en.title === "Daily views history" && en.sub.indexOf("Daily page opens (PV, new metric since " + VS + ")") === 0 && en.heads.join("|") === "Date|Page opens (PV)|Visitors (UV)|Opens/visitor|vs prev. day" && +en.kpis.pv.replace(/,/g, "") >= 0 && +en.kpis.uv.replace(/,/g, "") >= 0 && en.rows[0].badge === "today" && /^(Sun|Mon|Tue|Wed|Thu|Fri|Sat)$/.test(en.rows[0].dow) && en.note === rows.length + " days recorded" && en.updated.indexOf("Archive updated ") === 0 && en.bad.length === 0 && en.rows.length === rows.length, JSON.stringify({ title: en.title, sub: en.sub.slice(0, 90), heads: en.heads, note: en.note, updated: en.updated, bad: en.bad.slice(0, 3), badge: en.rows[0].badge, dow: en.rows[0].dow }));
await scrollDaily(14); await shot("p31_daily_en_1280.png");
// 6) RU
await ev("document.querySelector('#langSw button[data-lang=ru]').click(); true"); await sleep(1700); await waitReady("ru"); await sleep(450);
let ru = await dailyDom();
check("P33 俄语：标题/表头/说明/日期徽标全部本地化，面板内无中文残留", ru.lang === "ru" && ru.title === "История просмотров по дням" && ru.sub.indexOf("Открытия страниц (PV, новая метрика с " + VS + ")") === 0 && ru.heads.join("|") === "Дата|Открытия страниц (PV)|Посетители (UV)|Откр./посет.|К пред. дню" && +ru.kpis.pv.replace(/,/g, "") >= 0 && /^\d{4}-\d{2}-\d{2}$/.test(ru.kpis.peakDate) && ru.rows[0].badge === "сегодня" && ru.note === rows.length + " дн. с записями" && ru.updated.indexOf("Архив обновлён ") === 0 && ru.bad.length === 0 && ru.rows.length === rows.length, JSON.stringify({ title: ru.title, sub: ru.sub.slice(0, 90), heads: ru.heads, note: ru.note, updated: ru.updated, bad: ru.bad.slice(0, 3), badge: ru.rows[0].badge }));
await scrollDaily(14); await shot("p31_daily_ru_1280.png");
const legEn = (en.rows.find(r => r.legacy) || {}).legacy || "", legRu = (ru.rows.find(r => r.legacy) || {}).legacy || "";
check("P49 EN/RU 历史旧会话数已本地化（Legacy sessions / Старые сессии）", /^Legacy sessions: \d+$/.test(legEn) && /^Старые сессии: \d+$/.test(legRu), JSON.stringify({ legEn, legRu }));
// 7) mobile 390 (return zh)
await ev("document.querySelector('#langSw button[data-lang=zh]').click(); true"); await sleep(1700); await waitReady("zh"); await sleep(350);
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 }); await sleep(700);
let m = await dailyDom();
let hiddenOk = m.visCols.join("|") === "日期|页面打开（PV）|访客（UV）|较前日";
check("P33 390 手机：无横向溢出、表格占满容器、隐藏「打开/访客」列、保留日期/PV/UV/较前日", m.iw === 390 && m.docW <= 391 && m.tableW <= m.wrapW + 1 && hiddenOk && m.rows.length === rows.length, JSON.stringify({ iw: m.iw, docW: m.docW, tableW: m.tableW, wrapW: m.wrapW, vis: m.visCols }));
const mstats = await ev("(function(){var ps=Array.from(document.querySelectorAll('#dailyPanel .cstats .cstat'));return {n:ps.length,w:ps.map(function(p){return Math.round(p.getBoundingClientRect().width);}),cols:getComputedStyle(document.querySelector('#dailyPanel .cstats')).gridTemplateColumns.split(' ').length,btnW:Math.round(document.getElementById('dailyCsvBtn').getBoundingClientRect().width),panelW:Math.round(document.getElementById('dailyPanel').getBoundingClientRect().width)};})()");
check("P31 390 手机：4 个 KPI 2×2 排列、每日 CSV 按钮在面板内", mstats.n === 4 && mstats.cols === 2 && mstats.w.every(w => w > 100) && mstats.btnW < mstats.panelW, JSON.stringify(mstats));
await scrollDaily(12); await shot("p31_daily_zh_390.png");
// reset prefs so later suites aren't affected; verify no JS errors
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false });
await ev("localStorage.setItem('p12dailyRange','all'); localStorage.setItem('p12range','30'); true");
check("P31 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); ws.close(); if (passed !== results.length) process.exit(1); process.exit(0);
