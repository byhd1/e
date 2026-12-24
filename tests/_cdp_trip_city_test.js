// 测试：路线地址自动补全城市 + 城市定位参数 + 避免跨城市误匹配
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
await send("Page.enable"); await send("Runtime.enable");
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=zh" });
await sleep(2500);
for (let i = 0; i < 25; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }

async function fixture(dayCity, lodging, item) {
  const trip = { v: 1, active: "t1", trips: [{ id: "t1", title: "测试", created: "2026-12-16", days: { "2026-12-20": { city: dayCity, lodging, notes: "", items: [Object.assign({ id: "i1", eid: "e1", custom: 0, t: "测试活动", tm: "18:00", v: "", a: "", c: dayCity, u: "", cat: "other", ds: "", d: "2026-12-20", sd: "", ed: "", from: "", mode: "", line: "", note: "", booking: "", done: 0 }, item)] } } }] };
  await ev("localStorage.setItem('be_trips_v1', " + JSON.stringify(JSON.stringify(trip)) + "); location.reload(); true");
  await sleep(2500);
  for (let i = 0; i < 25; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
  await ev("window.__opened=[]; window.open=function(u){window.__opened.push(u); return null;}; true");
  await ev("document.getElementById('tabTripBtn').click(); true");
  await sleep(600);
  await ev("document.querySelector('#tripSection [data-act=route][data-mode=bus]').click(); true");
  await sleep(400);
  return await ev("window.__opened[0] || ''");
}
function dec(u) { return decodeURIComponent(u.replace(/\+/g, " ")); }

// 1) 场景：维捷布斯克，住宿只写街道（用户截图场景）
let u1 = await fixture("Витебск", "Октябрьская улица, 10", { c: "Витебск" });
let d1 = dec(u1);
check("1) 起点自动补全城市", d1.includes("Октябрьская улица, 10, Витебск~"), d1.slice(0, 140));
check("1) 路线带城市定位参数", u1.includes("ll=30.2029%2C55.1848") && u1.includes("mode=routes"), u1.slice(-60));
check("1) 地图链接待生成（非空）", u1.length > 40);

// 2) 住宿已含城市：不重复追加
let u2 = await fixture("Витебск", "Октябрьская улица, 10, Витебск", { c: "Витебск" });
let d2 = dec(u2);
check("2) 已含城市不重复", d2.includes("~Витебск") && !d2.includes("Витебск, Витебск"), d2.slice(0, 140));

// 3) 出发地为另一城市车站：不误加当天城市
let u3 = await fixture("Витебск", "Октябрьская улица, 10", { c: "Витебск", from: "Минск-Пассажирский" });
let d3 = dec(u3);
check("3) 出发地含其他城市不追加", d3.includes("Минск-Пассажирский~") && !d3.includes("Минск-Пассажирский, Витебск"), d3.slice(0, 150));

// 4) 街道名含城市词（ул. Витебская）：不能被误判为城市，仍需补当天城市
let u4 = await fixture("Минск", "ул. Витебская, 10", { c: "Минск", a: "ул. Мясникова 44" });
let d4 = dec(u4);
check("4) 街道名不误判为城市", d4.includes("ул. Витебская, 10, Минск~") && d4.includes("ул. Мясникова 44, Минск"), d4.slice(0, 180));

// 5) ул. Мира 不误判成城市 Мир
let u5 = await fixture("Минск", "ул. Мира, 10", { c: "Минск", a: "ул. Мясникова 44" });
let d5 = dec(u5);
check("5) 街道 Мира 不误判", d5.includes("ул. Мира, 10, Минск~") && u5.includes("ll=27.5615%2C53.9023"), d5.slice(0, 160));

// 6) 活动无地址仅城市：终点仍是城市，路线本地化（带城市中心）
let u6 = await fixture("Витебск", "Октябрьская улица, 10", { c: "Витебск", v: "", a: "" });
let d6 = dec(u6);
check("6) 无地址活动终点=城市且带定位", d6.includes("~Витебск") && u6.includes("ll=30.2029%2C55.1848"), d6.slice(0, 140));

// 7) 今日路线多点链接：起点/各点都带城市
let u7 = await fixture("Витебск", "Октябрьская улица, 10", { c: "Витебск", a: "ул. Ленина, 20" });
await ev("window.__opened=[]; document.querySelector('#tripSection [data-act=day-route]').click(); true");
await sleep(400);
let u7b = await ev("window.__opened[0] || ''");
let d7 = dec(u7b);
check("7) 今日路线多点带城市", d7.includes("Октябрьская улица, 10, Витебск~ул. Ленина, 20, Витебск") && u7b.includes("ll=30.2029%2C55.1848"), d7.slice(0, 170));

// 8) 城市输入框存在且可修改
const cityInput = await ev("!!document.querySelector('#tripSection .trip-city-input')");
check("8) 日期头部有城市输入框", cityInput === true);
await ev("try{localStorage.removeItem('be_trips_v1');}catch(e){}; true");
const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
ws.close(); process.exit(bad.length ? 2 : 0);
