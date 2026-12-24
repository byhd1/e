// 行程页 UX 改版测试 + 截图
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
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
async function shot(file, full) {
  let clip = null;
  if (full) {
    const m = await send("Page.getLayoutMetrics");
    const cs = m.result.cssContentSize;
    clip = { x: 0, y: 0, width: Math.min(cs.width, 1200), height: Math.min(cs.height, 2600), scale: 0.75 };
  }
  const r = await send("Page.captureScreenshot", Object.assign({ format: "png" }, clip ? { clip, captureBeyondViewport: true } : {}));
  fs.writeFileSync(file, Buffer.from(r.result.data, "base64"));
}
await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1100, height: 1400, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html" });
await sleep(1500);
await ev("try{localStorage.clear();}catch(e){}; location.reload(); true");
await sleep(2000);
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=zh" });
for (let i = 0; i < 30; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
// 加两个活动
await ev("(function(){var b=document.querySelectorAll('#list .trip-add'); b[0].click(); return true;})()");
await sleep(500);
await ev("(function(){var b=document.querySelectorAll('#list .trip-add.added'); var all=document.querySelectorAll('#list .trip-add'); for(var i=0;i<all.length;i++){ if(!all[i].classList.contains('added')){ all[i].click(); break; } } return true;})()");
await sleep(500);
await ev("document.getElementById('tabTripBtn').click(); true");
await sleep(700);
check("引导步骤显示", (await ev("document.querySelectorAll('.trip-guide-step').length")) === 3, await ev("document.querySelector('.trip-guide').textContent.trim().replace(/\\s+/g,' ').slice(0,80)"));
const visPlanInputs = await ev("Array.from(document.querySelectorAll('#tripSection .trip-plan input, #tripSection .trip-plan select')).filter(function(x){return x.offsetParent!==null;}).length");
check("默认不显示计划的输入框（折叠）", visPlanInputs === 0, "visible plan fields=" + visPlanInputs);
check("每项显示路线按钮与计划按钮", (await ev("document.querySelectorAll('#tripSection .trip-item').length")) >= 1 && (await ev("document.querySelectorAll('#tripSection [data-act=toggle-plan]').length")) >= 1);
// 填住宿
await ev("(function(){var el=document.querySelector('#tripSection .trip-lodging'); el.value='ул. Ленина 10, Минск'; el.dispatchEvent(new Event('input',{bubbles:true})); return true;})()");
await sleep(200);
// 展开第一项计划并填写
await ev("document.querySelector('#tripSection [data-act=toggle-plan]').click(); true");
await sleep(500);
check("点「填写出行计划」展开表单", (await ev("Array.from(document.querySelectorAll('#tripSection .trip-plan input')).filter(function(x){return x.offsetParent!==null;}).length")) >= 3);
const beforeShot = await ev("document.querySelectorAll('#tripSection .trip-plan-summary').length");
await ev("(function(){var el=document.querySelector('#tripSection .trip-plan input[data-f=line]'); el.value='1路公交 + 地铁2号线'; el.dispatchEvent(new Event('input',{bubbles:true})); return true;})()");
await sleep(300);
await ev("document.querySelector('#tripSection [data-act=toggle-plan]').click(); true");
await sleep(500);
const summary = await ev("(document.querySelector('#tripSection .trip-plan-summary')||{}).textContent || ''");
check("折叠后显示计划摘要", summary.includes("1路公交"), summary.trim());
await ev("window.__opened=[]; window.open=function(u){window.__opened.push(u); return null;}; true");
await ev("document.querySelector('#tripSection [data-act=route][data-mode=bus]').click(); true");
await sleep(300);
const opened = await ev("window.__opened");
check("路线按钮仍可用", !!(opened && opened[0] && opened[0].includes("rtt=mt")), opened && opened[0] && decodeURIComponent(opened[0]).slice(0, 120));
// 截图：折叠态（舒适视图）
await ev("window.scrollTo(0, 0); true");
await sleep(300);
await shot("tests/_trip_ui_collapsed.png", false);
// 展开计划再截图
await ev("document.querySelector('#tripSection [data-act=toggle-plan]').click(); true");
await sleep(500);
await shot("tests/_trip_ui_expanded.png", false);
// 空行程状态截图
await ev("try{localStorage.removeItem('be_trips_v1');}catch(e){}; location.reload(); true");
await sleep(2500);
for (let i = 0; i < 20; i++) { if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; await sleep(400); }
await ev("document.getElementById('tabTripBtn').click(); true");
await sleep(600);
check("空行程有明确引导与按钮", (await ev("document.querySelectorAll('#tripEmpty [data-act=go-events]').length")) === 1 && (await ev("!document.getElementById('tripEmpty').hidden")));
await shot("tests/_trip_ui_empty.png", false);
// 点「去活动页挑选活动」应切回活动
await ev("document.querySelector('#tripEmpty [data-act=go-events]').click(); true");
await sleep(600);
check("空状态按钮可跳回活动页", (await ev("document.getElementById('list').style.display")) !== "none");
const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
ws.close(); process.exit(bad.length ? 2 : 0);
