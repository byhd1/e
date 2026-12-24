// 三项修复测试：进行中活动归今天 / 删除后空日期消失 / 手机端坐标化路线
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
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=zh&t=" + Date.now() });
for (let i = 0; i < 30; i++) { await sleep(500); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
await ev("try{localStorage.clear();}catch(e){}; location.href='http://127.0.0.1:8765/index.html?lang=zh&t='+Date.now(); true");
await sleep(2500);
for (let i = 0; i < 30; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }

// ===== 1) 进行中活动：应落在今天，而不是开始日 =====
const hasYarmarka = await ev("!!document.querySelector('.card[data-id=\"ad7126f46bb745bd53ae\"] .trip-add')");
check("找到进行中的『Ярмарка』活动卡片", hasYarmarka === true);
if (hasYarmarka) {
  await ev("document.querySelector('.card[data-id=\"ad7126f46bb745bd53ae\"] .trip-add').click(); true");
  await sleep(800);
  await ev("document.getElementById('tabTripBtn').click(); true");
  await sleep(700);
  const data = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
  const days = Object.keys(data.trips[0].days);
  const today = await ev("(function(){var d=new Date(Date.now()+3*3600*1000);return d.toISOString().slice(0,10);})()");
  check("进行中活动加入后日期=今天", days.length === 1 && days[0] === today, "today=" + today + " days=" + JSON.stringify(days));
  check("日期分组不显示初始日 12月4日", !(await ev("(document.querySelector('#tripSection .trip-day-title')||{}).textContent||''")).includes("12月4日"), await ev("(document.querySelector('#tripSection .trip-day-title')||{}).textContent||''"));
  const sub = await ev("(document.querySelector('#tripSection .trip-item-sub')||{}).textContent||''");
  check("条目显示『进行中 · 至 1月16日』", sub.includes("进行中") && sub.includes("1月16日"), sub.trim());
  check("条目未被标为已结束", !sub.includes("已结束"), sub.trim());
  // ===== 2) 删除最后一条后，日期消失 =====
  await ev("document.querySelector('#tripSection [data-act=remove]').click(); true");
  await sleep(700);
  const data2 = JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
  check("删除活动后行程日期清空", Object.keys(data2.trips[0].days).length === 0, JSON.stringify(Object.keys(data2.trips[0].days)));
  check("页面上不再残留日期分组", (await ev("document.querySelectorAll('#tripSection .trip-day').length")) === 0, await ev("document.querySelectorAll('#tripSection .trip-day').length"));
  check("显示空行程提示", (await ev("document.querySelectorAll('#tripSection .trip-empty-days').length")) === 1);
}

// ===== 3) 手机端：坐标化路线 =====
await ev("try{localStorage.removeItem('be_trips_v1'); localStorage.removeItem('be_trip_geo_v1');}catch(e){}; true");
await send("Emulation.setUserAgentOverride", { userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1", platform: "iPhone" });
await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
const trip = { v: 1, active: "t1", trips: [{ id: "t1", title: "维捷布斯克", created: "2026-12-16", days: { "2026-12-20": { city: "Витебск", lodging: "Октябрьская улица, 10", notes: "", items: [{ id: "i1", eid: "e1", custom: 0, t: "测试活动", tm: "18:00", v: "", a: "ул. Ленина, 20", c: "Витебск", u: "", cat: "other", ds: "", d: "2026-12-20", sd: "", ed: "", from: "", mode: "", line: "", note: "", booking: "", done: 0 }] } } }] };
await ev("localStorage.setItem('be_trips_v1', " + JSON.stringify(JSON.stringify(trip)) + "); location.href='http://127.0.0.1:8765/index.html?lang=zh&m=' + Date.now(); true");
await sleep(3000);
for (let i = 0; i < 30; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
await ev("(function(){ window.__opened=[]; window.__geoMode='ok'; window.__fetchUrls=[]; window.open=function(u,t){ window.__opened.push({u:String(u),t:t||''}); return {}; }; window.fetch=function(url){ window.__fetchUrls.push(String(url)); if(window.__geoMode==='fail'){ return Promise.reject(new Error('fail')); } var u=String(url); if(u.indexOf('nominatim')>=0){ var q=decodeURIComponent(u.split('q=')[1]||''); var lat=(q.indexOf('Ленина')>=0)?55.190000:55.195640; var lon=(q.indexOf('Ленина')>=0)?30.200000:30.194338; return Promise.resolve({ok:true, json:function(){ return Promise.resolve([{lat:String(lat), lon:String(lon)}]); }}); } return Promise.resolve({ok:true, json:function(){ return Promise.resolve([]); }}); }; return true; })()");
await ev("document.getElementById('tabTripBtn').click(); true");
await sleep(700);
await ev("document.querySelector('#tripSection [data-act=route][data-mode=bus]').click(); true");
await sleep(1200);
const op1 = await ev("window.__opened[0] || null");
const fetchUrls = await ev("window.__fetchUrls");
check("手机端先请求地理编码", Array.isArray(fetchUrls) && fetchUrls.some(u => u.indexOf("nominatim") >= 0 && u.indexOf("countrycodes=by") >= 0), (fetchUrls || []).length + " 次请求");
check("手机端路线用坐标（rtext=lat,lon~lat,lon）", !!(op1 && op1.u.indexOf("55.195640%2C30.194338~55.190000%2C30.200000") >= 0), op1 && decodeURIComponent(op1.u).slice(0, 140));
check("手机端同标签打开（_self）", !!(op1 && op1.t === "_self"), op1 && op1.t);
check("手机端坐标路线仍带 rtt=mt 与城市中心", !!(op1 && op1.u.indexOf("rtt=mt") >= 0 && op1.u.indexOf("ll=30.2029%2C55.1848") >= 0), op1 && op1.u.slice(-55));
// 地理编码失败的兜底：回到文字地址路线
await ev("try{localStorage.removeItem('be_trip_geo_v1');}catch(e){}; window.__geoMode='fail'; window.__opened=[]; true");
await sleep(200);
await ev("document.querySelector('#tripSection [data-act=route][data-mode=bus]').click(); true");
await sleep(1200);
const op2 = await ev("window.__opened[0] || null");
check("地理编码失败时回退文字路线（带城市）", !!(op2 && decodeURIComponent(op2.u).indexOf("Октябрьская улица, 10, Витебск~ул. Ленина, 20, Витебск") >= 0), op2 && decodeURIComponent(op2.u).slice(0, 150));
// 恢复 UA
await send("Emulation.setUserAgentOverride", { userAgent: "" });
await ev("try{localStorage.clear();}catch(e){}; true");
const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) console.log("失败项: " + bad.map(b => b.name).join("; "));
ws.close(); process.exit(bad.length ? 2 : 0);
