// P26 人工审核区按统计页面语言本地化：中文/英文/俄语内容、日期、分类、原文对照；切换语言后同步；无 CJK 残留
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const BASE = "http://127.0.0.1:8765/owner-b159195d.html";
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 180)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
async function waitReview(lang) {
  for (let i = 0; i < 340; i++) {
    const ok = await ev("(function(){var d=document.getElementById('dash');return (window.__P12LANG||'ru')==='" + lang + "'&&!!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('.audit-item').length>0&&document.querySelectorAll('.audit-applied tbody tr').length>0;})()").catch(() => false);
    if (ok) return true; await sleep(100);
  }
  return false;
}
async function switchLang(lang) { await ev("(function(){var b=document.querySelector('#langSw button[data-lang=\"" + lang + "\"]');if(b)b.click();return !!b;})()"); await sleep(900); return waitReview(lang); }
async function snap() {
  return ev("(function(){var it=document.querySelector('.audit-item'),tl=it?it.querySelector('.audit-title a'):null,ev=it?it.querySelector('.audit-ev'):null,orig=it?it.querySelector('details.audit-orig'):null,top=it?it.querySelector('.audit-top'):null,chg=it?it.querySelector('.audit-changes'):null;var ap=document.querySelector('.audit-applied tbody tr');var body=document.getElementById('auditReviewBody');return {lang:window.__P12LANG,title:(document.getElementById('auditReviewTitle')||{}).textContent||'',stats:Array.from(document.querySelectorAll('.audit-stat')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();}),itemTitle:tl?tl.textContent:'',meta:top?top.innerText.replace(/\\s+/g,' ').trim():'',changes:chg?chg.innerText.replace(/\\s+/g,' ').trim():'',evidence:ev?ev.innerText.replace(/\\s+/g,' ').trim():'',hasOrig:!!orig,origSummary:orig?orig.querySelector('summary').textContent:'',origText:orig?(orig.textContent||'').replace(/\\s+/g,' ').trim().slice(0,160):'',what:(it?it.querySelector('.audit-meta'):null)?it.querySelector('.audit-meta').textContent:'',appliedTitle:ap?ap.querySelector('td a').textContent:'',appliedDate:ap?ap.children[1].textContent:'',appliedRow:ap?ap.innerText.replace(/\\s+/g,' ').trim().slice(0,220):'',cjk:((body&&body.innerText)||'').match(/[\\u3400-\\u9fff]/g)||[],cyrInTitle:(tl&&tl.textContent.match(/[А-Яа-яЁё]/g))||[],origCount:it?it.querySelectorAll('details.audit-orig').length:0,items:document.querySelectorAll('.audit-item').length};})()");
}
await send("Storage.clearDataForOrigin", { origin: "http://127.0.0.1:8765", storageTypes: "local_storage" });
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
await send("Page.navigate", { url: BASE + "?lang=zh&p26=" + Date.now() + "#k=" + encodeURIComponent(ACC.key) }); await sleep(1500);
let ok = await waitReview("zh"); await sleep(450);
let Z = await snap();
check("P26 中文：首条标题/说明/证据/城市/日期全部中文化（2026年12月24日 · 巴拉诺维奇）", ok && Z.lang === "zh" && Z.itemTitle.includes("巴拉诺维奇") && Z.cyrInTitle.length === 0 && Z.meta.includes("2026年12月24日") && Z.meta.includes("巴拉诺维奇") && Z.what.includes("婚姻登记处") && Z.evidence.includes("接待时间") && Z.changes.includes("节庆 → 其他"), JSON.stringify({ title: Z.itemTitle.slice(0, 60), meta: Z.meta, changes: Z.changes, evidence: Z.evidence.slice(0, 80), what: Z.what.slice(0, 90), cyr: Z.cyrInTitle }).slice(0, 600));
check("P26 中文：译文证据下方有折叠的「俄语原文」对照；已应用表标题/日期中文化", Z.hasOrig && Z.origSummary === "俄语原文" && Z.origText.includes("График приема") && /[\u3400-\u9fff]/.test(Z.appliedTitle) && Z.appliedDate.includes("年") && Z.appliedDate.includes("月") && Z.stats[1].includes("已应用活动 · 59 字段"), JSON.stringify({ hasOrig: Z.hasOrig, summary: Z.origSummary, appliedTitle: Z.appliedTitle.slice(0, 50), appliedDate: Z.appliedDate, stats: Z.stats }).slice(0, 500));
await ev("(function(){var e=document.getElementById('auditReviewTitle');if(e)e.scrollIntoView({block:'start'});window.scrollBy(0,-10);return true;})()"); await sleep(400); await shot("p26_review_zh_1280.png");
// --- EN via real language switch ---
ok = await switchLang("en"); await sleep(450); let E = await snap();
check("P26 切 English：标题/说明/证据/城市/日期/分类均为英文，无中文残留", ok && E.lang === "en" && E.title === "Manual review · events" && E.itemTitle.includes("The reception schedule") && E.meta.includes("December 24, 2026") && E.meta.includes("Baranovichi") && E.what.includes("registry office") && E.evidence.includes("Civil Registry Office") && E.changes.includes("Festival → Other") && E.cjk.length === 0, JSON.stringify({ title: E.itemTitle.slice(0, 80), meta: E.meta, changes: E.changes, cjk: E.cjk.length, what: E.what.slice(0, 90) }).slice(0, 650));
check("P26 English：原文对照为 Russian original；已应用表标题/日期英文化；无中文", E.hasOrig && E.origSummary === "Russian original" && E.origText.includes("График приема") && E.appliedTitle.length > 10 && E.appliedDate.includes("December") && E.cjk.length === 0, JSON.stringify({ hasOrig: E.hasOrig, summary: E.origSummary, appliedTitle: E.appliedTitle.slice(0, 60), appliedDate: E.appliedDate }).slice(0, 450));
await ev("(function(){var e=document.getElementById('auditReviewTitle');if(e)e.scrollIntoView({block:'start'});window.scrollBy(0,-10);return true;})()"); await sleep(400); await shot("p26_review_en_1280.png");
// --- RU via real language switch ---
ok = await switchLang("ru"); await sleep(450); let R = await snap();
check("P26 切 Русский：标题/说明/证据/日期/分类俄语，无中文残留", ok && R.lang === "ru" && R.title === "Ручная проверка · события" && R.itemTitle.startsWith("График приема") && R.meta.includes("24 декабря 2026") && R.meta.includes("Барановичи") && R.what.includes("ЗАГС") && R.evidence.includes("График приема") && R.changes.includes("Фестиваль → Другое") && R.cjk.length === 0, JSON.stringify({ title: R.itemTitle.slice(0, 70), meta: R.meta, changes: R.changes, cjk: R.cjk.length, what: R.what.slice(0, 80), evidence: R.evidence.slice(0, 100) }).slice(0, 700));
check("P26 Русский：证据直接用俄文原文（不重复折叠）；已应用表俄文化", R.origCount === 0 && R.appliedTitle.length > 10 && R.appliedDate.includes("декабря") && R.stats[1].includes("Применено событий · 59 полей"), JSON.stringify({ origCount: R.origCount, appliedTitle: R.appliedTitle.slice(0, 50), appliedDate: R.appliedDate, stats: R.stats }).slice(0, 450));
// --- switch back to zh + mobile ---
ok = await switchLang("zh"); await sleep(300);
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
await send("Page.navigate", { url: BASE + "?lang=zh&p26m=" + Date.now() }); await sleep(1400); ok = await waitReview("zh"); await sleep(500);
const M = await ev("({iw:innerWidth,docW:document.documentElement.scrollWidth,items:document.querySelectorAll('.audit-item').length,title:(document.getElementById('auditReviewTitle')||{}).textContent||'',itemTitle:(document.querySelector('.audit-item .audit-title a')||{}).textContent||''})");
check("P26 390 手机中文：本地化后无横向溢出、39 条正常", ok && M.iw === 390 && M.docW <= 390 && M.items === 39 && M.title === "人工审核 · 活动" && M.itemTitle.includes("巴拉诺维奇"), JSON.stringify(M).slice(0, 400));
await ev("(function(){var e=document.getElementById('auditReviewTitle');if(e)e.scrollIntoView({block:'start'});window.scrollBy(0,-8);return true;})()"); await sleep(400); await shot("p26_review_zh_390.png");
check("P26 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
