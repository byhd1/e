// P17 质量看板本地回归：覆盖率条 / 缺价缺时来源 / LLM 今日用量 / watch / 黄金样本 / 预算 / 4 只读
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = []; let reqs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Network.requestWillBeSent") reqs.push(m.params.request.url); if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 150)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
const abGet = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/get/")).length;
const abHit = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/hit/")).length;
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1050, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
await send("Page.navigate", { url: "http://127.0.0.1:8765/" + ACC.filename + "?p17=" + Date.now() + "&lang=zh#k=" + encodeURIComponent(ACC.key) }); await sleep(1900);
for (let i = 0; i < 90; i++) { const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('#qualityBars .qbar').length===4&&document.querySelectorAll('#costStats .cstat').length===4;})()").catch(() => false); if (ok) break; await sleep(150); }
const C = await ev("(function(){return {bars:Array.from(document.querySelectorAll('#qualityBars .qbar')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();}),llm:document.getElementById('qualityLlmSum').textContent,applied:document.getElementById('qualityApplied').textContent.replace(/\\s+/g,' ').trim(),watch:document.getElementById('qualityWatch').textContent.replace(/\\s+/g,' ').trim(),foot:document.getElementById('qualityFoot').textContent.replace(/\\s+/g,' ').trim(),missing:document.querySelectorAll('#qualityMissing tbody tr').length,golden:!!document.querySelector('#qualityFoot a[href=\"./golden-sample.json\"]'),budget:document.getElementById('budgetTop').textContent,right:document.getElementById('budgetRight').textContent,docW:document.documentElement.scrollWidth,innerW:innerWidth};})()");
check("P17 质量面板：4 条覆盖率（P55 709 后：时间 67.4% / 票价 55.9% / 场馆 92.8% / 地址 88.7%）+ 目标差值", C.bars.length === 4 && C.bars[0].includes("67.4%") && C.bars[0].includes("478/709") && C.bars[1].includes("55.9%") && C.bars[1].includes("396/709") && C.bars[2].includes("92.8%") && C.bars[2].includes("658/709") && C.bars[3].includes("88.7%") && C.bars[3].includes("629/709") && C.bars.every(x => x.includes("目标 ≥")), JSON.stringify(C.bars));
check("P17 LLM 用量/应用/缓存 + 缺价缺时来源 Top 8 + 黄金样本下载 + 7 天回查", C.llm.includes("今日") && /子额度 ¥3\/天/.test(C.llm) && C.applied.includes("累计应用") && /venue \+\d+/.test(C.applied) && C.applied.includes("缓存") && C.missing === 8 && C.golden && /来源健康：(37\/38（异常：mdrama-by）|38\/38 · 全部正常)/.test(C.foot) && C.foot.includes("25 个官网详情页") && C.foot.includes("30 条"), C.llm + " | " + C.applied + " | " + C.foot);
check("P17 取消/改期提醒有信号 + 预算条已计入今日用量（标准档 ¥10/月 ¥300）", C.watch.includes("取消/改期提醒") && C.watch.includes("可能改期") && !C.watch.includes("未发现明确信号") && C.budget.includes("今日预算 ¥10.00 · 已用 ¥") && /剩余 ¥[\d.]+/.test(C.budget) && C.right.includes("本月 ¥") && C.right.includes("¥300 · 标准档"), C.budget + " | " + C.right);
check("P17 只读：5 个 Abacus /get、0 个 /hit；新增同源 quality.json 与 golden-sample 链接", abGet() === 5 && abHit() === 0 && reqs.some(u => u.includes("quality.json")) && C.golden, `get=${abGet()} hit=${abHit()}`);
await ev("document.getElementById('qualityTitle').scrollIntoView({block:'start'}); true"); await sleep(400); await shot("p17_quality_1280.png");
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 }); await sleep(650);
const M = await ev("({bars:document.querySelectorAll('#qualityBars .qbar').length,docW:document.documentElement.scrollWidth,innerW:innerWidth,missing:document.querySelectorAll('#qualityMissing tr').length})");
check("P17 质量面板 390 手机：4 条覆盖、来源表、无横向溢出", M.bars === 4 && M.missing >= 2 && M.docW <= M.innerW + 1, JSON.stringify(M));
await shot("p17_quality_390.png");
check("P17 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
