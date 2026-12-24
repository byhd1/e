// 线上版「我的行程」冒烟测试（Chrome CDP）
const live = "https://byhd1.github.io/e/?lang=zh&v=" + Date.now();
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let targets = null;
for (let i = 0; i < 20; i++) {
  try { targets = await (await fetch("http://127.0.0.1:9223/json")).json(); if (targets.some(t => t.type === "page")) break; } catch (e) {}
  await sleep(500);
}
const page = targets && targets.find(t => t.type === "page");
if (!page) { console.log("NO TARGET"); process.exit(1); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.result && r.result.exceptionDetails) throw new Error("JS EXC: " + JSON.stringify(r.result.exceptionDetails.exception));
  return r.result && r.result.result ? r.result.result.value : undefined;
};
const results = [];
function check(name, cond, info) { results.push({ name, ok: !!cond }); console.log((cond ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
await send("Page.enable"); await send("Runtime.enable");
await send("Page.navigate", { url: live });
for (let i = 0; i < 40; i++) { await sleep(500); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
const btnN = await ev("document.querySelectorAll('#list .trip-add').length");
check("线上活动卡片带＋行程按钮", btnN > 0, "count=" + btnN);
check("线上行程标签存在", (await ev("!!document.getElementById('tabTripBtn')")) === true, await ev("document.getElementById('tabTripBtn').textContent.trim()"));
await ev("try{localStorage.removeItem('be_trips_v1');}catch(e){}; true");
await ev("document.querySelector('#list .trip-add').click(); true");
await sleep(700);
const saved = JSON.parse(await ev("localStorage.getItem('be_trips_v1') || 'null'"));
check("线上添加活动到行程", !!(saved && saved.trips && saved.trips.length && Object.values(saved.trips[0].days)[0].items.length === 1));
await ev("document.getElementById('tabTripBtn').click(); true");
await sleep(600);
check("线上行程页显示条目", (await ev("document.querySelectorAll('#tripSection .trip-item').length")) === 1, await ev("document.querySelectorAll('#tripSection .trip-item').length"));
await ev("(function(){var el=document.querySelector('#tripSection .trip-lodging'); el.value='ул. Ленина 10, Минск'; el.dispatchEvent(new Event('input',{bubbles:true})); window.__opened=[]; window.open=function(u){window.__opened.push(u); return null;}; return true;})()");
await sleep(300);
await ev("document.querySelector('#tripSection [data-act=route][data-mode=bus]').click(); true");
await sleep(400);
const opened = await ev("window.__opened");
check("线上路线按钮生成 Yandex 链接", !!(opened && opened[0] && opened[0].startsWith("https://yandex.by/maps/?rtext=") && opened[0].includes("rtt=mt")), opened && opened[0]);
await ev("try{localStorage.removeItem('be_trips_v1');}catch(e){}; true");
const bad = results.filter(r => !r.ok);
console.log("\n==== 线上 " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
ws.close(); process.exit(bad.length ? 2 : 0);
