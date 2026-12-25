// P24/P34 私密看板「人工审核 · 活动」：P34（12-21 导出）后 0 待定、39 已复核（28 采纳 / 11 保持）、36 自动应用、7 移出；三语 + 390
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
async function waitReview(lang) {
  for (let i = 0; i < 340; i++) {
    const ok = await ev("(function(){var d=document.getElementById('dash');return (window.__P12LANG||'ru')==='" + lang + "'&&!!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('#auditReviewBody .audit-stats').length>0&&document.querySelectorAll('tr[data-audit-resolved]').length>0&&document.querySelectorAll('details.audit-applied:not(.audit-resolved) tbody tr').length>0;})()").catch(() => false);
    if (ok) return true; await sleep(100);
  }
  return false;
}
async function open(lang, tag) {
  await send("Page.navigate", { url: BASE + "?lang=" + lang + "&p24" + tag + "=" + Date.now() + "#k=" + encodeURIComponent(ACC.key) });
  await sleep(1400); const ok = await waitReview(lang); await sleep(350); return ok;
}
const cjkCount = (s) => (String(s).match(/[\u3400-\u9fff]/g) || []).length;
await send("Storage.clearDataForOrigin", { origin: "http://127.0.0.1:8765", storageTypes: "local_storage" });
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
const Z = await (async () => {
  const ok = await open("zh", "a");
  const z = await ev("(function(){var box=document.getElementById('auditReviewBody');function row(id){var r=document.querySelector('tr[data-audit-resolved=\"'+id+'\"]');return r?(r.textContent||'').replace(/\\s+/g,' ').trim():'';}return {title:(document.getElementById('auditReviewTitle')||{}).textContent||'',sub:((document.getElementById('auditReviewSub')||{}).textContent||'').slice(0,160),stats:Array.from(document.querySelectorAll('.audit-stat')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();}),chips:Array.from(document.querySelectorAll('#auditReviewBody .audit-chip')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();}),items:document.querySelectorAll('.audit-item').length,resolvedRows:document.querySelectorAll('tr[data-audit-resolved]').length,autoRows:document.querySelectorAll('details.audit-applied:not(.audit-resolved) tbody tr').length,headers:Array.from(document.querySelectorAll('.audit-applied summary')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim().slice(0,70);}),pendingBtns:document.querySelectorAll('.audit-btn').length,rows:{a:row('03441c1979d6c521ed5a'),b:row('34524f59c69713a1e40c'),c:row('7e54d7d7eb4aec60bc77'),d:row('ad7126f46bb745bd53ae')}};})()");
  return { ok, z };
})();
const z = Z.z;
check("P24/P34 中文看板：630 审核 / 39 已复核（28 采纳·11 保持）/ 0 待复核 / 7 移出；0 待定卡 + 39 已复核行 + 36 自动行", Z.ok && z.title === "人工审核 · 活动" && z.stats[0].startsWith("630") && z.stats[1].startsWith("39") && z.stats[1].includes("28 采纳") && z.stats[1].includes("11 保持") && z.stats[2].startsWith("0") && z.stats[3].startsWith("7") && z.items === 0 && z.resolvedRows === 39 && z.autoRows === 36 && z.chips.join("|") === "全部 0" && z.sub.includes("724 个活动") && z.headers.length === 2, JSON.stringify(z).slice(0, 1000));
check("P24/P34 中文已复核记录：三条 12-21 采纳均显示已应用字段（标题+开放时间 / 分类问答 / 场馆）", z.rows.a.includes("已应用字段") && z.rows.a.includes("圣诞集市") && z.rows.a.includes("开放时间") && z.rows.a.includes("周一至周五 16:00–21:00") && z.rows.b.includes("已应用字段") && z.rows.b.includes("分类: 问答") && z.rows.c.includes("已应用字段") && z.rows.c.includes("场馆") && z.rows.c.includes("别廖兹卡"), JSON.stringify(z.rows).slice(0, 700));
check("P24/P34 待定清空后无待定操作按钮，已复核与自动应用两表正常", z.pendingBtns === 0 && z.autoRows === 36 && z.resolvedRows === 39, JSON.stringify({ pendingBtns: z.pendingBtns, autoRows: z.autoRows, resolvedRows: z.resolvedRows }));
await ev("(function(){var t=document.getElementById('auditReviewTitle');if(t)t.scrollIntoView({block:'start'});window.scrollBy(0,-10);return true;})()"); await sleep(400); await shot("p24_review_zh_1280.png");
const RT = await (async () => { const ok = await open("ru", "r"); const r = await ev("(function(){var b=document.getElementById('auditReviewBody');return {t:(document.getElementById('auditReviewTitle')||{}).textContent||'',body:b?b.innerText:'',all:b?b.textContent:''};})()"); return { ok, t: r.t, body: r.body, all: r.all }; })();
check("P24/P34 俄语审核区：标题/统计/已复核表俄语、无中文残留", RT.ok && RT.t === "Ручная проверка · события" && RT.body.includes("Проверено вручную") && RT.body.includes("28 принято") && RT.all.includes("Поля применены") && RT.all.includes("Проверенные записи") && cjkCount(RT.body) === 0, JSON.stringify({ title: RT.t, cjk: cjkCount(RT.body), head: RT.body.slice(0, 150) }));
const ET = await (async () => { const ok = await open("en", "e"); const r = await ev("(function(){var b=document.getElementById('auditReviewBody');return {t:(document.getElementById('auditReviewTitle')||{}).textContent||'',body:b?b.innerText:'',all:b?b.textContent:''};})()"); return { ok, t: r.t, body: r.body, all: r.all }; })();
check("P24/P34 英语审核区：Manual review · events、28 accepted 英文、无中文残留", ET.ok && ET.t === "Manual review · events" && ET.body.includes("Reviewed") && ET.body.includes("28 accepted") && ET.all.includes("Fields applied") && ET.all.includes("Reviewed record") && cjkCount(ET.body) === 0, JSON.stringify({ title: ET.t, cjk: cjkCount(ET.body), head: ET.body.slice(0, 150) }));
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
const M = await (async () => { const ok = await open("zh", "m"); await sleep(500); return { ok, ...(await ev("({iw:innerWidth,docW:document.documentElement.scrollWidth,items:document.querySelectorAll('.audit-item').length,resolvedRows:document.querySelectorAll('tr[data-audit-resolved]').length,title:(document.getElementById('auditReviewTitle')||{}).textContent||''})")) }; })();
check("P24/P34 390 手机：审核区 0 待定 / 39 已复核，无页面横向溢出", M.ok && M.iw === 390 && M.docW <= 390 && M.items === 0 && M.resolvedRows === 39 && M.title === "人工审核 · 活动", JSON.stringify(M));
await ev("(function(){var t=document.getElementById('auditReviewTitle');if(t)t.scrollIntoView({block:'start'});window.scrollBy(0,-8);return true;})()"); await sleep(400); await shot("p24_review_zh_390.png");
check("P24/P34 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
