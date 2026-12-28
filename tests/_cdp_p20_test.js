// P20 标题修复 CDP：52f8 活动在 中文/俄语/英语 详情弹窗中显示官方新闻标题，日期/分类/免费不变，不再出现“明天17:00”
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const live = "http://127.0.0.1:8765/index.html";
const EID = "52f853e465ebf2883a1d";
// P61：52f8 展期已在 2026-12-27 结束并从公开数据下线；标题修复仍由 test_p20.py 静态守卫。
if (!fs.readFileSync("site/index.html", "utf8").includes('"' + EID + '"')) {
  console.log("PASS P20 52f8 已过期下线；标题修复由 test_p20.py 静态守卫"); process.exit(0);
}
const OFFICIAL = "В Художественном музее покажут новогодние игрушки и открытки из прошлого века";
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
async function open(lang) {
  await send("Page.navigate", { url: live + "?lang=" + lang + "&nostats=1&event=" + EID + "&p20=" + Date.now() }); await sleep(1700);
  for (let i = 0; i < 100; i++) { try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} await sleep(100); }
  for (let i = 0; i < 80; i++) { const ok = await ev("(function(){var o=document.getElementById('evOverlay'),t=document.getElementById('evTitle');return !!(o&&!o.hidden&&t&&t.textContent.trim());})()").catch(() => false); if (ok) break; await sleep(100); }
  await sleep(400);
  return ev("(function(){var x=JSON.parse(document.getElementById('events-data').textContent||'[]').filter(function(e){return e.id==='52f853e465ebf2883a1d';})[0]||{};var ov=document.getElementById('evOverlay');return {title:(document.getElementById('evTitle')||{}).textContent||'',overlay:(ov&&ov.innerText||'').replace(/\\s+/g,' ').trim().slice(0,520),t:x.t,d:x.d,sd:x.sd,tm:x.tm,cat:x.cat,f:x.f,p:x.p,zh:x.tl&&x.tl.zh,en:x.tl&&x.tl.en,lang:document.documentElement.lang};})()");
}
let Z = await open("zh");
check("P20 中文弹窗：标题=官方新闻标题中译，不再出现“明天17:00”；日期区间/分类未动；条件免费已改非免费", Z.title === "艺术博物馆将展出上世纪的新年玩具和贺卡" && !Z.overlay.includes("明天17:00") && Z.overlay.includes("11月26日") && Z.overlay.includes("12月27日") && Z.overlay.includes("展览") && !Z.overlay.includes("免费") && Z.d === "2026-12-27" && Z.sd === "2026-11-26" && Z.tm === "" && Z.cat === "exhibition" && (Z.f === 0 || Z.f === false) && Z.p === "", JSON.stringify({ title: Z.title, overlay: Z.overlay.slice(0, 200), d: Z.d, sd: Z.sd, tm: Z.tm, cat: Z.cat, f: Z.f, p: Z.p }));
await shot("p20_title_zh_1280.png");
let R = await open("ru");
check("P20 俄语弹窗：显示官方俄语标题，无“Завтра в 17:00”；时间/分类保持；不显示 Бесплатно", R.title === OFFICIAL && !R.overlay.includes("Завтра в 17:00") && R.overlay.includes("26 ноября") && R.overlay.includes("27 декабря") && R.d === "2026-12-27" && R.sd === "2026-11-26" && R.cat === "exhibition" && (R.f === 0 || R.f === false) && !R.overlay.includes("Бесплатно"), JSON.stringify({ title: R.title, overlay: R.overlay.slice(0, 170) }));
let E = await open("en");
check("P20 英语弹窗：标题=官方标题英译，不再是 Tomorrow at 17:00；不显示 Free", E.title === "The Art Museum will display New Year toys and postcards from the past century" && !E.overlay.includes("Tomorrow at 17:00") && E.en === E.title && E.cat === "exhibition" && (E.f === 0 || E.f === false) && !E.overlay.includes("Free"), JSON.stringify({ title: E.title, en: E.en, overlay: E.overlay.slice(0, 150) }));
check("P20 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
