// P25：看板版块顺序——运营成本移到人工审核之前（质量→成本→人工审核），成本数据正常渲染
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const BASE = "http://127.0.0.1:8765/owner-b159195d.html";
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 160)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
await send("Page.navigate", { url: BASE + "?lang=zh&p25=" + Date.now() + "#k=" + encodeURIComponent(ACC.key) }); await sleep(1600);
for (let i = 0; i < 330; i++) { const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('#auditReviewBody .audit-stats').length>0&&document.querySelectorAll('#costDays tr').length>0;})()").catch(() => false); if (ok) break; await sleep(100); }
await sleep(500);
const R = await ev("(function(){var p=function(id){var e=document.getElementById(id);if(!e)return null;var r=e.getBoundingClientRect();return {y:Math.round(r.top+scrollY),h:Math.round(r.height)};};var q=p('qualityTitle'),c=p('costTitle'),a=p('auditReviewTitle'),t=p('tblTitle');return {q:q,c:c,a:a,t:t,auditItems:document.querySelectorAll('.audit-item').length,resolvedItems:document.querySelectorAll('#auditReviewBody .audit-resolved tbody tr').length,costStats:(document.getElementById('costStats')||{}).textContent.replace(/\\s+/g,' ').trim().slice(0,220),budgetTop:(document.getElementById('budgetTop')||{}).textContent||'',costRows:document.querySelectorAll('#costDays tr').length};})()");
const okOrder = !!(R.q && R.c && R.a && R.t && R.q.y < R.c.y && R.c.y < R.a.y && R.a.y < R.t.y);
check("P25/P34 版块顺序：数据质量 → 运营成本 → 人工审核 → 月度归档；P34 后待复核 0 条、已复核 39 条正常渲染", okOrder && R.auditItems === 0 && R.resolvedItems === 39, JSON.stringify({ q: R.q && R.q.y, cost: R.c && R.c.y, audit: R.a && R.a.y, monthly: R.t && R.t.y, auditItems: R.auditItems, resolvedItems: R.resolvedItems }));
check("P25 运营成本数据正常渲染：预算条 + 成本卡 + 每日明细", (R.budgetTop || "").includes("今日预算") && (R.costStats || "").length > 20 && R.costRows >= 2, JSON.stringify({ budgetTop: R.budgetTop, costStats: R.costStats, costRows: R.costRows }).slice(0, 420));
await ev("(function(){var e=document.getElementById('costTitle');if(e)e.scrollIntoView({block:'start'});window.scrollBy(0,-12);return true;})()"); await sleep(450); await shot("p25_cost_before_review_zh_1280.png");
check("P25 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
