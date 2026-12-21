// P14 运营成本面板本地回归：今日/近7/近30/累计、每日明细、成本构成、估算标注、CSV、4 只读计数、390
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const OWNER = ACC.filename, KEY = ACC.key;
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
await send("Page.navigate", { url: "http://127.0.0.1:8765/" + OWNER + "?p14=" + Date.now() + "&lang=zh#k=" + encodeURIComponent(KEY) }); await sleep(1800);
for (let i = 0; i < 90; i++) { const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('#costDays tr').length>=2&&document.getElementById('sTotal').textContent.trim()!=='—';})()").catch(() => false); if (ok) break; await sleep(150); }
const C = await ev("(function(){return {cards:Array.from(document.querySelectorAll('#costStats .cstat')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();}),days:Array.from(document.querySelectorAll('#costDays tr')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();}),brk:Array.from(document.querySelectorAll('#costBreak tr')).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();}),upd:document.getElementById('costUpdated').textContent,hint:document.getElementById('costRangeHint').textContent,csv:!!document.getElementById('costCsvBtn'),docW:document.documentElement.scrollWidth,innerW:innerWidth};})()");
check("P14 成本面板：4 张卡（今日/近7/近30/累计）+ 每日明细（12-20 今日含 LLM / 12-19 估算 ¥0.25）+ 成本构成 6 行 + 更新/覆盖提示 + CSV", C.cards.length === 4 && C.cards[0].includes("今日成本") && C.cards[0].includes("实际 usage") && C.cards[2].includes("近 30 天") && /¥\d+\.\d\d/.test(C.cards[2]) && C.days.length >= 2 && C.days[0].includes("今天") && C.days[0].includes("实") && C.days.some(x => x.includes("12/19") && x.includes("估") && x.includes("¥0.25")) && C.brk.length === 6 && C.brk.some(x => x.includes("DeepSeek 翻译") && /¥\d+\.\d\d/.test(x)) && C.brk.some(x => x.includes("GitHub Actions") && x.includes("¥0.00") && /\d+ 分钟/.test(x)) && C.brk.some(x => x.includes("GitHub Pages") && x.includes("¥0.00")) && C.brk.some(x => x.includes("Abacus") && x.includes("¥0.00")) && C.brk.some(x => x.includes("域名 / HTTPS") && x.includes("¥0.00")) && C.csv && /保留/.test(C.hint), JSON.stringify(C));
check("P14 只读：仍仅 5 个 Abacus /get + 同源 ops-costs.json；无 /hit", abGet() === 5 && abHit() === 0 && reqs.some(u => u.includes("ops-costs.json")), `get=${abGet()} hit=${abHit()}`);
await ev("document.getElementById('costTitle').scrollIntoView({block:'start'}); true"); await sleep(400); await shot("p14_costs_1280.png");
// CSV download button triggers a blob click without error
const csvOk = await ev("(function(){try{var b=document.getElementById('costCsvBtn'); b.click(); return true;}catch(e){return false;}})()"); await sleep(300);
check("P14 下载成本 CSV 按钮可点击不报错", csvOk === true);
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 }); await sleep(650);
const M = await ev("({cards:document.querySelectorAll('#costStats .cstat').length,docW:document.documentElement.scrollWidth,innerW:innerWidth,brk:document.querySelectorAll('#costBreak tr').length,csv:!!document.getElementById('costCsvBtn')})");
check("P14 成本面板 390 手机：4 卡、6 行构成、CSV、无横向溢出", M.cards === 4 && M.brk === 6 && M.csv && M.docW <= M.innerW + 1, JSON.stringify(M));
await shot("p14_costs_390.png");
check("P14 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
