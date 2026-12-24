// 测试：分享链接导入（#trip=...）与导出数据结构
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr, awaitPromise = true) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise, returnByValue: true });
  if (r.result && r.result.exceptionDetails) throw new Error("JS EXC: " + JSON.stringify(r.result.exceptionDetails.exception));
  return r.result && r.result.result ? r.result.result.value : undefined;
};
const results = [];
function check(name, cond, info) { results.push({ name, ok: !!cond }); console.log((cond ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
await send("Page.enable"); await send("Runtime.enable");
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=zh" });
for (let i = 0; i < 30; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
// 创建一条行程数据
await ev("document.querySelector('#list .trip-add').click(); true");
await sleep(400);
const tripRaw = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
const trip = tripRaw.trips[0];
trip.title = "测试分享行程";
const code = Buffer.from(unescape(encodeURIComponent(JSON.stringify({ trip }))), "binary").toString("base64");
const shareUrl = "http://127.0.0.1:8765/index.html?share=1#trip=" + code;
// 在新文档加载前注入 confirm=true（模拟用户点击确定）
await send("Page.addScriptToEvaluateOnNewDocument", { source: "window.confirm=function(){return true;}; window.prompt=function(){return 'ok';};" });
await send("Page.navigate", { url: shareUrl });
await sleep(3000);
for (let i = 0; i < 20; i++) { await sleep(400); if (await ev("document.querySelectorAll('#tripSection .trip-day').length").catch(() => 0)) break; }
const after = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
check("分享链接导入新行程", after.trips.length === tripRaw.trips.length + 1, "trips=" + after.trips.length);
check("导入行程标题正确", after.trips[after.trips.length - 1].title === "测试分享行程", after.trips[after.trips.length - 1].title);
check("导入后自动切到行程页", (await ev("!document.getElementById('tripSection').hidden")) === true);
check("导入后显示导入的条目", (await ev("document.querySelectorAll('#tripSection .trip-item').length")) >= 1, await ev("document.querySelectorAll('#tripSection .trip-item').length"));
check("分享 hash 已清理为 #trip", (await ev("location.hash")) === "#trip", await ev("location.hash"));
const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) process.exit(2);
ws.close(); process.exit(0);
