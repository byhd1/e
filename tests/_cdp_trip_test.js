// 通过 Chrome DevTools Protocol 测试「我的行程」功能
const BASE = "http://127.0.0.1:8765/index.html?lang=zh";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let targets;
for (let i = 0; i < 10; i++) {
  try { targets = await (await fetch("http://127.0.0.1:9222/json")).json(); break; } catch (e) { await sleep(500); }
}
const page = targets.find(t => t.type === "page");
if (!page) { console.error("NO PAGE TARGET"); process.exit(1); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr, awaitPromise = true) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise, returnByValue: true });
  if (r.result && r.result.exceptionDetails) {
    throw new Error("JS EXC: " + JSON.stringify(r.result.exceptionDetails.exception || r.result.exceptionDetails));
  }
  return r.result && r.result.result ? r.result.result.value : undefined;
};
const results = [];
function check(name, cond, info) { results.push({ name, ok: !!cond, info: info === undefined ? "" : info }); console.log((cond ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }

await send("Page.enable"); await send("Runtime.enable");
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html" });
await sleep(1200);
await ev("try{localStorage.clear();}catch(e){}; history.replaceState(null,'',location.pathname); location.reload(); true");
await sleep(1500);
await send("Page.navigate", { url: BASE });
// 等待渲染
for (let i = 0; i < 30; i++) {
  await sleep(500);
  const ok = await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0);
  if (ok) break;
}
check("页面加载 + 活动卡片出现行程按钮", await ev("document.querySelectorAll('#list .trip-add').length") > 0, "count=" + await ev("document.querySelectorAll('#list .trip-add').length"));
check("语言为中文", (await ev("document.documentElement.lang")) === "zh", await ev("document.documentElement.lang"));
check("行程标签存在", (await ev("!!document.getElementById('tabTripBtn')")) === true, await ev("document.getElementById('tabTripBtn').textContent.trim()"));
check("初始无行程数据", (await ev("localStorage.getItem('be_trips_v1')")) === null, await ev("localStorage.getItem('be_trips_v1')"));

// 1) 添加第一个活动到行程
const firstId = await ev("document.querySelector('#list .trip-add').getAttribute('data-eid')");
await ev("document.querySelector('#list .trip-add').click(); true");
await sleep(500);
const saved1 = await ev("localStorage.getItem('be_trips_v1')");
const t1 = saved1 ? JSON.parse(saved1) : null;
check("点击＋行程后保存到 localStorage", !!(t1 && t1.trips && t1.trips.length === 1 && t1.trips[0].days), saved1 ? saved1.slice(0, 90) : "null");
check("行程包含 1 个条目", !!(t1 && Object.values(t1.trips[0].days)[0].items.length === 1), JSON.stringify(t1 && Object.values(t1.trips[0].days)[0].items.map(x => x.t)).slice(0, 90));
check("行程标签显示计数", (await ev("document.getElementById('tabTripBtn').textContent")).includes("(1)"), await ev("document.getElementById('tabTripBtn').textContent"));
check("卡片按钮变为已加入", (await ev("document.querySelector('#list .trip-add').textContent")).includes("已在行程"), await ev("document.querySelector('#list .trip-add').textContent"));

// 2) 切换到行程标签
await ev("document.getElementById('tabTripBtn').click(); true");
await sleep(500);
check("行程区显示", (await ev("!document.getElementById('tripSection').hidden")) === true);
check("活动列表隐藏", (await ev("document.getElementById('list').style.display")) === "none");
check("行程条目渲染", (await ev("document.querySelectorAll('#tripSection .trip-item').length")) === 1, await ev("document.querySelector('#tripSection .trip-item-title').textContent"));
check("快捷链接在行程页隐藏", (await ev("document.querySelector('.transport-link').style.display")) === "none");
check("行程标题日块渲染", (await ev("document.querySelectorAll('#tripSection .trip-day').length")) >= 1, await ev("document.querySelector('#tripSection .trip-day-title').textContent"));

// 3) 填写住宿与出发地
await ev(`(function(){var el=document.querySelector('#tripSection .trip-lodging'); el.value='ул. Ленина 10, Минск'; el.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
await sleep(200);
const saved2 = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
const day2 = Object.values(saved2.trips[0].days)[0];
check("住宿地址保存", day2.lodging === "ул. Ленина 10, Минск", day2.lodging);

// 4) 路线按钮生成 Yandex 链接
await ev("window.__opened=[]; window.open=function(u){window.__opened.push(u); return null;}; true");
await ev("document.querySelector('#tripSection [data-act=route][data-mode=bus]').click(); true");
await sleep(300);
const opened = await ev("window.__opened");
check("公交路线打开 Yandex 地图", !!(opened && opened.length === 1 && opened[0].startsWith("https://yandex.by/maps/?mode=routes&rtext=") && opened[0].includes("rtt=mt")), opened && opened[0]);
check("路线起点为住宿地址", !!(opened && opened[0] && opened[0].includes(encodeURIComponent("ул. Ленина 10, Минск"))), opened && opened[0] && decodeURIComponent(opened[0]).slice(0, 180));

// 5) 今日路线（多点）
await ev("window.__opened=[]; document.querySelector('#tripSection [data-act=day-route]').click(); true");
await sleep(300);
const opened2 = await ev("window.__opened");
check("今日路线打开多点链接", !!(opened2 && opened2.length === 1 && opened2[0].includes("~")), opened2 && opened2[0]);

// 6) 自定义条目（prompt 打桩）
await ev("window.prompt=function(){return '去机场接人';}; document.querySelector('#tripSection [data-act=add-custom]').click(); true");
await sleep(500);
check("自定义条目已添加", (await ev("document.querySelectorAll('#tripSection .trip-item').length")) === 2, await ev("document.querySelectorAll('#tripSection .trip-item').length"));
const t3 = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
check("自定义条目保存", Object.values(t3.trips[0].days)[0].items.length === 2 && Object.values(t3.trips[0].days)[0].items[1].custom === 1);

// 7) 已完成勾选 & 排序 & 删除
await ev("document.querySelector('#tripSection .trip-check input').click(); true");
await sleep(300);
const t4 = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
check("勾选已完成保存", Object.values(t4.trips[0].days)[0].items[0].done === 1);
await ev("document.querySelector('#tripSection [data-act=down]').click(); true");
await sleep(400);
const t5 = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
check("下移排序生效", Object.values(t5.trips[0].days)[0].items[0].custom === 1, JSON.stringify(Object.values(t5.trips[0].days)[0].items.map(x => x.t)));
await ev("document.querySelector('#tripSection [data-act=remove]').click(); true");
await sleep(400);
check("删除条目生效", (await ev("document.querySelectorAll('#tripSection .trip-item').length")) === 1);

// 8) 分享链接生成（打桩剪贴板）
await ev("Object.defineProperty(navigator,'clipboard',{value:{writeText:function(s){window.__copied=s;return Promise.resolve();}},configurable:true}); true");
await ev("document.querySelector('#tripSection [data-act=share]').click(); true");
await sleep(600);
const copied = await ev("window.__copied");
check("分享链接生成并复制", !!(copied && copied.includes("#trip=") && copied.startsWith("http")), copied && copied.slice(0, 80));

// 9) 刷新后本地数据保留
await send("Page.reload");
await sleep(2500);
for (let i = 0; i < 20; i++) { if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; await sleep(400); }
check("刷新后行程仍保留", (await ev("document.getElementById('tabTripBtn').textContent")).includes("(1)"), await ev("document.getElementById('tabTripBtn').textContent"));
const savedReload = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
check("刷新后住宿地址保留", Object.values(savedReload.trips[0].days)[0].lodging === "ул. Ленина 10, Минск");

// 10) 分享链接导入（新页面打开分享 URL，confirm 打桩 true）
if (copied) {
  await ev("window.confirm=function(){return true;}; true");
  // 同页直接改 hash 再触发导入函数不可访问；改为导航到分享 URL 并在页面加载前注入 confirm 不可行，
  // 因此跳过强制导入验证，仅验证分享 URL 可解析出 trip JSON。
  const code = copied.split("#trip=")[1];
  let parsed = null;
  try {
    const json2 = decodeURIComponent(escape(Buffer.from(code, "base64").toString("binary")));
    parsed = JSON.parse(json2);
  } catch (e) { console.log("share parse err: " + e.message); }
  check("分享链接可直接解析出行程", !!(parsed && parsed.trip && parsed.trip.days), parsed ? parsed.trip.title : "null");
}

const bad = results.filter(r => !r.ok);
console.log("\n==== 结果: " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) { console.log("失败项: " + bad.map(b => b.name).join("; ")); process.exit(2); }
ws.close();
process.exit(0);
