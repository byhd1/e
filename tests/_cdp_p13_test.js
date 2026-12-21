// P13 地区浏览（州 → 城市）本地回归：首页 geo 归因脚本（本地不计数）、看板州/城市下钻、4 只读计数、无溢出
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const OWNER = ACC.filename, KEY = ACC.key;
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = []; let reqs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Network.requestWillBeSent") reqs.push(m.params.request.url); if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 160)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
const abHit = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/hit/")).length;
const abGet = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/get/")).length;
const BASE = "http://127.0.0.1:8765/";
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });

// 1) local index: geo-data + __p12GeoView; local host guard → no hits when invoked
reqs = []; await send("Page.navigate", { url: BASE + "index.html?lang=zh&p13=" + Date.now() }); await sleep(1100);
for (let i = 0; i < 90; i++) { try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} await sleep(80); }
await sleep(900);
const I = await ev("(function(){var gd=JSON.parse(document.getElementById('geo-data').textContent||'{}');var ev=JSON.parse(document.getElementById('events-data').textContent||'[]');var e=ev.filter(function(x){return x.c==='Борисов';})[0]||ev[0];if(window.__p12GeoView)window.__p12GeoView(e);return {maps:Object.keys(gd.cities||{}).length,regions:Object.keys(gd.regions||{}).length,minsk:gd.cities['Минск'],borisov:gd.cities['Борисов'],fn:typeof window.__p12GeoView, ev:e.c,vis:Array.from(document.querySelectorAll('a,button')).filter(function(x){return /地区浏览|州 → 城市/.test(x.textContent||'');}).length};})()");
await sleep(700);
check("P13 本地首页：geo-data 城市/州映射注入；__p12GeoView 存在；本地不计数（0 hit）；首页无地区看板入口", I.maps >= 18 && I.regions === 8 && I.minsk.id === "minsk" && I.minsk.region === "minsk-city" && I.borisov.region === "minsk" && I.fn === "function" && I.vis === 0 && abHit() === 0, JSON.stringify({I, hits: abHit()}));

// 2) dashboard geo section
  reqs = []; await send("Page.navigate", { url: BASE + OWNER + "?p13=" + Date.now() + "&lang=zh#k=" + encodeURIComponent(KEY) }); await sleep(1800);
for (let i = 0; i < 80; i++) { const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('#regionList tr.reg').length===8&&document.getElementById('sTotal').textContent.trim()!=='—';})()").catch(() => false); if (ok) break; await sleep(150); }
const G0 = await ev("(function(){var rs=Array.from(document.querySelectorAll('#regionList tr.reg'));var cs=Array.from(document.querySelectorAll('#cityList tr'));return {n:rs.length,list:rs.map(function(t){return [t.getAttribute('data-rid'),t.children[1].textContent.trim()];}),on:(rs.filter(function(t){return t.classList.contains('on');})[0]||{}).getAttribute?rs.filter(function(t){return t.classList.contains('on');})[0].getAttribute('data-rid'):'',title:document.getElementById('geoCityTitle').textContent,cities:cs.map(function(t){return t.textContent.replace(/\\s+/g,' ').trim();}),sum:document.getElementById('geoSum').textContent.replace(/\\s+/g,' ').trim(),upd:document.getElementById('geoUpdated').textContent,docW:document.documentElement.scrollWidth,innerW:innerWidth};})()");
check("P13 看板地区浏览：8 个州/直辖市行（明斯克市独立、明斯克州、6 州、其他）；默认选中最高浏览州；城市明细有数据", G0.n === 8 && G0.list.some(x => x[0] === "minsk-city" && parseInt(x[1], 10) >= 1) && G0.list.some(x => x[0] === "minsk" && parseInt(x[1], 10) >= 1) && G0.list.some(x => x[0] === G0.on && parseInt(x[1], 10) === Math.max.apply(null, G0.list.map(y => parseInt(y[1], 10) || 0))) && G0.title.includes("城市明细") && G0.cities.length >= 1 && G0.cities.some(x => /[0-9]/.test(x)) && G0.docW <= G0.innerW + 1, JSON.stringify(G0));
// 3) drilldown 明斯克州 → 鲍里索夫
await ev("document.querySelector('#regionList tr.reg[data-rid=\"minsk\"]').click(); true"); await sleep(450);
const G1 = await ev("(function(){return {title:document.getElementById('geoCityTitle').textContent,cities:Array.from(document.querySelectorAll('#cityList tr')).map(function(t){return t.textContent.replace(/\\s+/g,' ').trim();}),on:(document.querySelector('#regionList tr.reg.on')||{}).getAttribute?document.querySelector('#regionList tr.reg.on').getAttribute('data-rid'):''};})()");
check("P13 下钻明斯克州：选中行=明斯克州，城市明细=鲍里索夫（州为大体、城市为具体）", G1.on === "minsk" && G1.title.includes("明斯克州") && G1.cities.length >= 1 && G1.cities.some(x => x.includes("鲍里索夫") && /[0-9]/.test(x)), JSON.stringify(G1));
await ev("document.querySelector('#regionList tr.reg[data-rid=\"minsk-city\"]').click(); true"); await sleep(350);
const G2 = await ev("({title:document.getElementById('geoCityTitle').textContent,cities:Array.from(document.querySelectorAll('#cityList tr')).map(function(t){return t.textContent.replace(/\\s+/g,' ').trim();})})");
check("P13 明斯克市与明斯克州分开：明斯克市 → 明斯克（不含鲍里索夫）", G2.title.includes("明斯克市") && G2.cities.some(x => x.includes("明斯克") && /[0-9]/.test(x)) && !G2.cities.some(x => x.includes("鲍里索夫")), JSON.stringify(G2));
await ev("document.querySelector('#regionList tr.reg[data-rid=\"brest\"]').click(); true"); await sleep(350);
const G3 = await ev("({title:document.getElementById('geoCityTitle').textContent,cities:Array.from(document.querySelectorAll('#cityList tr')).map(function(t){return t.textContent.replace(/\\s+/g,' ').trim();})})");
check("P13 下钻布列斯特州：城市明细=布列斯特", G3.title.includes("布列斯特州") && G3.cities.some(x => x.includes("布列斯特") && /[0-9]/.test(x)), JSON.stringify(G3));
await ev("document.querySelector('#geoTitle').scrollIntoView({block:'start'}); true"); await sleep(350); await shot("p13_geo_1280.png");
check("P13 看板只读：5 个 Abacus /get + 同源归档；无 /hit", abHit() === 0 && abGet() === 5, `get=${abGet()} hit=${abHit()}`);
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 }); await sleep(600);
const M = await ev("(function(){var rs=document.querySelectorAll('#regionList tr.reg').length;return {rs:rs,docW:document.documentElement.scrollWidth,innerW:innerWidth,geoW:Math.round(document.getElementById('geoSum').getBoundingClientRect().width)};})()");
check("P13 看板 390：州表 8 行、无横向溢出", M.rs === 8 && M.docW <= M.innerW + 1, JSON.stringify(M));
await shot("p13_geo_390.png");
check("P13 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
