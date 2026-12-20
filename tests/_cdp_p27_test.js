// P27 人工审核决定上线后的公开站回归：623 活动、7 条非活动移除、采纳字段生效、新标题译文可用
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const BASE = "http://127.0.0.1:8765/index.html";
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 180)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
await send("Page.navigate", { url: BASE + "?lang=zh&p27=" + Date.now() }); await sleep(1800); for (let i = 0; i < 110; i++) { try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} await sleep(100); } await sleep(600);
const D = await ev("(function(){var ev=JSON.parse(document.getElementById('events-data').textContent||'[]');var by={};ev.forEach(function(e){by[e.id]=e;});var g=function(id){return by[id]||{};};var hidden=['199b0481536680c4624a','6d69a7a3867c7a2a407d','59ba2b7af9c966176a91','c1f6a223346a11720e7f','3dc142f5f13afb7c8982','4d87e49ffd440a365e2d','848bdd8e393739f39b38'];return {n:ev.length,hiddenPresent:hidden.filter(function(i){return !!by[i];}),ad:g('ad7126f46bb745bd53ae'),cap:g('30158bf301c6275fa744'),fool:g('f782ef5337dd83b54242'),quest:g('0f1b05db128065a4cb9e'),hold:g('34524f59c69713a1e40c'),dupPending:g('03441c1979d6c521ed5a'),cards:document.querySelectorAll('.card').length};})()");
check("P27 公开站：623 活动，7 条 approved 非活动全部消失；待定/暂缓保持", D.n === 623 && D.hiddenPresent.length === 0 && D.cards === 623 && D.hold.cat === "concert" && D.dupPending.t.indexOf("Завтра") === 0, JSON.stringify({ n: D.n, hidden: D.hiddenPresent, cards: D.cards, holdCat: D.hold.cat }).slice(0, 450));
check("P27 公开站：采纳字段生效（标题/分类/开放时间/时间）且新标题三语译文可用", D.ad.t === "Рождественская ярмарка «Каляды над Дзвиной»" && D.ad.oh.indexOf("Пн–Пт 16:00–21:00") === 0 && D.ad.tl.zh.includes("德维纳河畔的圣诞集市") && D.cap.t === "Тайна Снежной Капибары" && D.cap.cat === "kids" && D.cap.tm === "11:00" && D.cap.tl.zh === "雪地水豚之谜" && D.fool.t === "Дурак вашего мужа" && D.fool.tl.zh === "您丈夫的傻瓜" && D.quest.cat === "other", JSON.stringify({ ad: D.ad.t, adTl: D.ad.tl.zh, cap: D.cap.t, capTl: D.cap.tl.zh, fool: D.fool.t, foolTl: D.fool.tl.zh, quest: D.quest.cat }).slice(0, 500));
// 打开 30158 详情（中文）验证新标题/时间/分类
await send("Page.navigate", { url: BASE + "?lang=zh&nostats=1&event=30158bf301c6275fa744&p27m=" + Date.now() }); await sleep(1800); for (let i = 0; i < 110; i++) { try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} await sleep(100); } for (let i = 0; i < 70; i++) { const ok = await ev("(function(){var o=document.getElementById('evOverlay'),t=document.getElementById('evTitle');return !!(o&&!o.hidden&&t&&t.textContent.trim());})()").catch(() => false); if (ok) break; await sleep(100); } await sleep(400);
const M = await ev("(function(){var o=document.getElementById('evOverlay');return {title:(document.getElementById('evTitle')||{}).textContent||'',text:(o&&o.innerText||'').replace(/\\s+/g,' ').trim().slice(0,260)};})()");
check("P27 公开站详情：30158 → 「雪地水豚之谜」+ 11:00 + 亲子；旧 CTA 标题不再显示", M.title === "雪地水豚之谜" && M.text.includes("11:00") && M.text.includes("亲子") && !M.text.includes("AI演员"), JSON.stringify(M).slice(0, 450));
await shot("p27_public_30158_zh_1280.png");
check("P27 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
