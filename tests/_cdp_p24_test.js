// P24 私密看板「人工审核 · 活动」：39 条待复核、分类筛选、决定保存/导出、已应用 36、RU/EN 无中文残留、390
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const BASE = "http://127.0.0.1:8765/owner-b159195d.html";
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 200)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
async function waitReview() { for (let i = 0; i < 320; i++) { const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('.audit-item').length>0;})()").catch(() => false); if (ok) return true; await sleep(100); } return false; }
async function open(lang, tag) {
  await send("Page.navigate", { url: BASE + "?lang=" + lang + "&p24" + tag + "=" + Date.now() + "#k=" + encodeURIComponent(ACC.key) });
  await sleep(1400); const ok = await waitReview(); await sleep(400); return ok;
}
const reviewText = () => ev("(function(){var t=document.getElementById('auditReviewTitle'),s=document.getElementById('auditReviewSub'),b=document.getElementById('auditReviewBody');return ((t&&t.textContent)||'')+'\\n'+((s&&s.textContent)||'')+'\\n'+((b&&b.innerText)||'');})()");
const cjkCount = (s) => (String(s).match(/[\u3400-\u9fff]/g) || []).length;
await send("Storage.clearDataForOrigin", { origin: "http://127.0.0.1:8765", storageTypes: "local_storage" });
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
// 1) 中文：加载、计数、列表
let ok = await open("zh", "a");
const Z = await ev("(function(){var A=document.getElementById('auditReviewBody');return {title:(document.getElementById('auditReviewTitle')||{}).textContent||'',sub:((document.getElementById('auditReviewSub')||{}).textContent||'').slice(0,80),stats:Array.from(document.querySelectorAll('.audit-stat')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();}),chips:Array.from(document.querySelectorAll('.audit-chip')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();}),items:document.querySelectorAll('.audit-item').length,appliedRows:document.querySelectorAll('.audit-applied tbody tr').length,none:(document.querySelectorAll('.audit-item').length===0),hasLocal:!!localStorage.getItem('p12lang')};})()");
check("P24 中文看板加载：标题「人工审核 · 活动」；630 审核 / 36 应用 / 39 待复核 / 14 低置信；39 张卡片 + 36 已应用行", ok && Z.title === "人工审核 · 活动" && Z.stats[0].startsWith("630") && Z.stats[1].startsWith("36") && Z.stats[2].startsWith("39") && Z.stats[3].startsWith("14") && Z.items === 39 && Z.appliedRows === 36, JSON.stringify(Z).slice(0, 600));
await ev("(function(){var t=document.getElementById('auditReviewTitle');if(t)t.scrollIntoView({block:'start'});window.scrollBy(0,-10);return true;})()"); await sleep(400); await shot("p24_review_zh_1280.png");
// 2) 分类筛选
await ev("document.querySelector('.audit-chip[data-audit-filter=\"non_event\"]').click(); true"); await sleep(400);
const NF = await ev("({n:document.querySelectorAll('.audit-item').length,cats:Array.from(document.querySelectorAll('.audit-item')).map(function(x){return x.getAttribute('data-cat');}),on:(document.querySelector('.audit-chip.on')||{}).textContent||''})");
check("P24 分类筛选「疑似非活动/新闻」：7 条且均为 non_event", NF.n === 7 && NF.cats.every(c => c === "non_event") && NF.on.indexOf("疑似非活动") === 0, JSON.stringify(NF));
await ev("document.querySelector('.audit-chip[data-audit-filter=\"all\"]').click(); true"); await sleep(300);
// 3) 决定：采纳 / 保持 / 待定 存 localStorage；导出 JSON
const firstId = await ev("document.querySelector('.audit-item').getAttribute('data-audit-id')");
await ev("document.querySelector('.audit-item .audit-btn[data-dec=\"approve\"]').click(); true"); await sleep(350);
const D1 = await ev("({decided:(document.getElementById('auditDecided')||{}).textContent||'',stored:JSON.parse(localStorage.getItem('p12audit_decisions_v1')||'{}'),on:(document.querySelector('.audit-item .audit-btn.on')||{}).textContent||''})");
let okDec = D1.decided.includes("1/39") && D1.stored[firstId] === "approve" && D1.on === "采纳建议";
await ev("document.querySelector('.audit-item .audit-btn[data-dec=\"reject\"]').click(); true"); await sleep(300);
const D2 = await ev("JSON.parse(localStorage.getItem('p12audit_decisions_v1')||'{}')"); okDec = okDec && D2[firstId] === "reject";
await ev("window.__p24blob=null;window.__p24orig=URL.createObjectURL;URL.createObjectURL=function(b){window.__p24blob=b;return window.__p24orig.call(URL,b);};document.getElementById('auditExportJson').click();true"); await sleep(400);
const EXP = await ev("(async function(){try{var b=window.__p24blob; if(!b)return {err:'no blob'}; var j=JSON.parse(await b.text()); return {n:j.decisions.length,first:j.decisions.filter(function(x){return x.id==='"+firstId+"';})[0],summary:j.summary.pending};}catch(e){return {err:String(e)};}})()");
okDec = okDec && EXP.n === 39 && EXP.first && EXP.first.decision === "reject" && EXP.summary === 39;
check("P24 决定交互：采纳→保持原样 写入 localStorage；导出 JSON 含 39 条决定", okDec, JSON.stringify({ D1: { decided: D1.decided, on: D1.on }, D2: D2[firstId], EXP: EXP }).slice(0, 450));
await ev("document.getElementById('auditClear').click(); true"); await sleep(350);
const D3 = await ev("({store:localStorage.getItem('p12audit_decisions_v1'),decided:(document.getElementById('auditDecided')||{}).textContent||''})");
check("P24 清除本机决定：localStorage 清空、已决定 0/39", !D3.store && D3.decided.includes("0/39"), JSON.stringify(D3));
// 4) RU / EN 无中文残留
ok = await open("ru", "r"); const RT = await reviewText(); const RTitle = await ev("(document.getElementById('auditReviewTitle')||{}).textContent||''");
check("P24 俄语审核区：标题与按钮俄语、正文无中文残留", ok && RTitle === "Ручная проверка · события" && RT.includes("Проверено") && RT.includes("Принять совет") && RT.includes("Ждут проверки") && cjkCount(RT) === 0, JSON.stringify({ title: RTitle, cjk: cjkCount(RT), head: RT.slice(0, 140) }));
ok = await open("en", "e"); const ET = await reviewText(); const ETitle = await ev("(document.getElementById('auditReviewTitle')||{}).textContent||''");
check("P24 英语审核区：Manual review · events、英文按钮、无中文残留", ok && ETitle === "Manual review · events" && ET.includes("Audited") && ET.includes("Accept suggestion") && ET.includes("Pending review") && cjkCount(ET) === 0, JSON.stringify({ title: ETitle, cjk: cjkCount(ET), head: ET.slice(0, 140) }));
// 5) 390 mobile zh
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
ok = await open("zh", "m"); await sleep(700);
const M = await ev("({iw:innerWidth,docW:document.documentElement.scrollWidth,items:document.querySelectorAll('.audit-item').length,title:(document.getElementById('auditReviewTitle')||{}).textContent||''})");
check("P24 390 手机：审核区可用、无页面横向溢出", ok && M.iw === 390 && M.docW <= 390 && M.items === 39 && M.title === "人工审核 · 活动", JSON.stringify(M));
await ev("(function(){var t=document.getElementById('auditReviewTitle');if(t)t.scrollIntoView({block:'start'});window.scrollBy(0,-8);return true;})()"); await sleep(400); await shot("p24_review_zh_390.png");
check("P24 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
