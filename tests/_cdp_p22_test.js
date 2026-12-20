// P22 全量审核修正后的页面回归：条件免费→非免费、圣诞活动日期/时间/票价、哈利波特标题/展期/票价、分类修正
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const BASE = "http://127.0.0.1:8765/index.html";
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
async function ready() { for (let i = 0; i < 110; i++) { try { if (await ev("!!window.__p1Ready")) return true; } catch (e) {} await sleep(100); } return false; }
async function open(lang, id) {
  await send("Page.navigate", { url: BASE + "?lang=" + lang + "&nostats=1&event=" + id + "&p22=" + Date.now() }); await sleep(1500); await ready();
  for (let i = 0; i < 80; i++) { const ok = await ev("(function(){var o=document.getElementById('evOverlay'),t=document.getElementById('evTitle');return !!(o&&!o.hidden&&t&&t.textContent.trim());})()").catch(() => false); if (ok) break; await sleep(100); }
  await sleep(350);
  return ev("(function(){var o=document.getElementById('evOverlay');var x=JSON.parse(document.getElementById('events-data').textContent||'[]').filter(function(e){return e.id==='"+id+"';})[0]||{};return {title:(document.getElementById('evTitle')||{}).textContent||'',text:(o&&o.innerText||'').replace(/\\s+/g,' ').trim(),t:x.t,sd:x.sd,d:x.d,e:x.e,tm:x.tm,p:x.p,f:x.f,cat:x.cat,oh:x.oh,zh:x.tl&&x.tl.zh,docW:document.documentElement.scrollWidth,innerW:innerWidth};})()");
}
await send("Page.navigate", { url: BASE + "?lang=zh&p22b=" + Date.now() }); await sleep(1600); await ready(); await sleep(500);
const D = await ev("(function(){var ev=JSON.parse(document.getElementById('events-data').textContent||'[]');var g=function(id){return ev.filter(function(e){return e.id===id;})[0]||{};};return {n:ev.length,cats:{theater:g('607456b48246d04990c7').cat,concert:g('cbe41f6ee81fa3cb067c').cat,standup:g('b36b21f0f289fe5d2432').cat,show:g('9d3788d2351e8491cf82').cat,show2:g('880ea79dce53a70e8c1d').cat},tm:g('f2a7ab964e8bf9ca6fda').tm,f613:[g('f613ccc9bdf486c2cf04').d,g('f613ccc9bdf486c2cf04').oh,g('f613ccc9bdf486c2cf04').p],free:g('52f853e465ebf2883a1d').f};})()");
check("P22 列表数据：623 活动（P27 移出 7 条后）；分类修正（theater/concert/standup/show）；时间 17:30；f613 日期/开放时间/票价；52f8 非免费", D.n === 623 && D.cats.theater === "theater" && D.cats.concert === "concert" && D.cats.standup === "standup" && D.cats.show === "show" && D.cats.show2 === "show" && D.tm === "17:30" && D.f613[0] === "2027-01-07" && D.f613[1] === "10:00–19:00" && D.f613[2].includes("25 BYN") && (D.free === 0 || D.free === false), JSON.stringify(D));
let F = await open("zh", "f613ccc9bdf486c2cf04");
check("P22 修正后圣诞活动弹窗（中文）：1月7日 + 10:00–19:00 + 成人 25/儿童 20 BYN，不再错在 12月20日", F.title.includes("皇家") && F.text.includes("1月7日") && F.text.includes("10:00–19:00") && F.text.includes("25 BYN") && F.text.includes("20 BYN") && !F.text.includes("12月20日") && F.d === "2027-01-07" && F.sd === "2027-01-07" && F.oh === "10:00–19:00", JSON.stringify({ title: F.title, text: F.text.slice(0, 300), d: F.d, sd: F.sd, oh: F.oh }));
await shot("p22_f613_zh_1280.png");
let B = await open("zh", "52f853e465ebf2883a1d");
check("P22 条件免费修正：52f8 不再显示“免费”徽标；分类展览/日期区间不变", (B.f === 0 || B.f === false) && !B.text.includes("免费") && B.text.includes("展览") && B.text.includes("11月26日 – 12月27日") && B.title === "艺术博物馆将展出上世纪的新年玩具和贺卡", JSON.stringify({ title: B.title, f: B.f, p: B.p, text: B.text.slice(0, 170) }));
await shot("p22_52f8_zh_1280.png");
let H = await open("ru", "33acedc96401b9f0fb24");
check("P22 标题/展期修正：哈利波特「Гарри Поттер в Доме Кино」；19 ноября – 13 января；от 10 до 15 BYN", H.title === "Гарри Поттер в Доме Кино" && H.text.includes("19 ноября – 13 января") && H.text.includes("от 10 до 15 BYN") && H.sd === "2026-11-19" && H.d === "2027-01-13" && H.e === "2027-01-13", JSON.stringify({ title: H.title, text: H.text.slice(0, 200), sd: H.sd, d: H.d }));
check("P22 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
