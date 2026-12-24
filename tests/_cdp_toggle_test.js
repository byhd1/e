// 测试：活动卡片「＋ 行程」按钮再次点击取消添加（toggle）
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
const results = [];
function check(name, cond, info) { results.push({ name, ok: !!cond }); console.log((cond ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
await send("Page.enable"); await send("Runtime.enable"); await send("Emulation.setUserAgentOverride", { userAgent: "" });
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=zh&tg=" + Date.now() });
for (let i = 0; i < 30; i++) { await sleep(500); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
await ev("try{localStorage.clear();}catch(e){}; location.href='http://127.0.0.1:8765/index.html?lang=zh&tg='+Date.now(); true");
await sleep(2500);
for (let i = 0; i < 30; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }

const firstId = await ev("document.querySelector('#list .trip-add').getAttribute('data-eid')");
const btnSel = '.trip-add[data-eid="' + firstId + '"]';

// 1) 第一次点击：加入
await ev("document.querySelector('" + btnSel + "').click(); true");
await sleep(700);
let data = JSON.parse(await ev("localStorage.getItem('be_trips_v1') || 'null'"));
check("1) 首次点击加入行程", !!(data && data.trips.length === 1 && Object.values(data.trips[0].days)[0].items.length === 1));
check("1) 按钮变为已加入并提示可取消", (await ev("document.querySelector('" + btnSel + "').classList.contains('added')")) === true && (await ev("document.querySelector('" + btnSel + "').textContent")).includes("已在行程") && (await ev("document.querySelector('" + btnSel + "').getAttribute('title')")) === "再次点击取消添加", await ev("document.querySelector('" + btnSel + "').getAttribute('title')"));
check("1) 行程标签计数为 1", (await ev("document.getElementById('tabTripBtn').textContent")).includes("(1)"), await ev("document.getElementById('tabTripBtn').textContent"));

// 2) 第二次点击同一按钮：取消添加
await ev("document.querySelector('" + btnSel + "').click(); true");
await sleep(700);
data = JSON.parse(await ev("localStorage.getItem('be_trips_v1') || 'null'"));
const leftItems = data ? Object.values(data.trips[0].days).reduce((n, d) => n + d.items.length, 0) : 0;
check("2) 再次点击从行程移除", leftItems === 0, "剩余=" + leftItems);
check("2) 空日期被清理", !data || Object.keys(data.trips[0].days).length === 0, data ? JSON.stringify(Object.keys(data.trips[0].days)) : "no data");
check("2) 按钮恢复为「＋ 行程」", (await ev("document.querySelector('" + btnSel + "').classList.contains('added')")) === false && (await ev("document.querySelector('" + btnSel + "').textContent")).includes("行程") && (await ev("document.querySelector('" + btnSel + "').getAttribute('title')")) === "加入我的行程", await ev("document.querySelector('" + btnSel + "').textContent.trim()"));
check("2) 行程标签不再显示计数", !(await ev("document.getElementById('tabTripBtn').textContent")).includes("("), await ev("document.getElementById('tabTripBtn').textContent"));

// 3) 第三次点击：可再次加入（toggle 可逆）
await ev("document.querySelector('" + btnSel + "').click(); true");
await sleep(700);
data = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
check("3) 再次点击可重新加入", Object.values(data.trips[0].days).reduce((n, d) => n + d.items.length, 0) === 1 && (await ev("document.querySelector('" + btnSel + "').classList.contains('added')")) === true);

// 4) 加入第二个活动，取消第一个，第二个保留
await ev("(function(){var all=document.querySelectorAll('#list .trip-add'); for(var i=0;i<all.length;i++){ if(!all[i].classList.contains('added')){ all[i].click(); break; } } return true;})()");
await sleep(700);
data = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
check("4) 已加入两个活动", Object.values(data.trips[0].days).reduce((n, d) => n + d.items.length, 0) === 2);
await ev("document.querySelector('" + btnSel + "').click(); true");
await sleep(700);
data = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
const remain = Object.values(data.trips[0].days).reduce((n, d) => n + d.items.length, 0);
check("4) 取消第一个后第二个仍保留", remain === 1, "剩余=" + remain);
check("4) 第一个按钮恢复未加入、第二个仍已加入", (await ev("document.querySelector('" + btnSel + "').classList.contains('added')")) === false && (await ev("Array.from(document.querySelectorAll('#list .trip-add.added')).length")) === 1);

// 5) 取消最后一个后，页面行程页恢复空状态
const addedId = await ev("(document.querySelector('#list .trip-add.added')||{getAttribute:function(){return ''}}).getAttribute('data-eid')");
if (addedId) {
  await ev("(document.querySelector('#list .trip-add.added')).click(); true");
  await sleep(700);
  await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(600);
  check("5) 全部取消后行程页为空状态", (await ev("document.querySelectorAll('#tripSection .trip-day').length")) === 0 && (await ev("document.querySelectorAll('#tripSection .trip-empty-days').length")) === 1);
}
await ev("try{localStorage.clear();}catch(e){}; true");
const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) console.log("失败项: " + bad.map(b => b.name).join("; "));
ws.close(); process.exit(bad.length ? 2 : 0);
