// P21 展期/开放时间 CDP：62ca 卡片与详情弹窗（中/俄/英）显示 12-17 → 01-31、免费、开放时间三语
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const BASE = "http://127.0.0.1:8765/index.html";
const EID = "62ca52b139063891c48a";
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
async function open(lang) {
  await send("Page.navigate", { url: BASE + "?lang=" + lang + "&nostats=1&event=" + EID + "&p21=" + Date.now() }); await sleep(1500); await ready();
  for (let i = 0; i < 80; i++) { const ok = await ev("(function(){var o=document.getElementById('evOverlay'),t=document.getElementById('evTitle');return !!(o&&!o.hidden&&t&&t.textContent.trim());})()").catch(() => false); if (ok) break; await sleep(100); }
  await sleep(350);
  return ev("(function(){var o=document.getElementById('evOverlay');var x=JSON.parse(document.getElementById('events-data').textContent||'[]').filter(function(e){return e.id==='62ca52b139063891c48a';})[0]||{};return {title:(document.getElementById('evTitle')||{}).textContent||'',text:(o&&o.innerText||'').replace(/\\s+/g,' ').trim(),d:x.d,sd:x.sd,e:x.e,tm:x.tm,f:x.f,cat:x.cat,p:x.p,oh:x.oh,ohi:x.ohi,zh:x.tl&&x.tl.zh,en:x.tl&&x.tl.en,docW:document.documentElement.scrollWidth,innerW:innerWidth};})()");
}
// 1) 列表卡片：中文应显示 12月17日 – 1月31日 + 中文开放时间 + 免费/展览
await send("Page.navigate", { url: BASE + "?lang=zh&p21c=" + Date.now() }); await sleep(1600); await ready(); await sleep(900);
const card = await ev("(function(){var c=document.querySelector('.card[data-id=\"62ca52b139063891c48a\"]');if(!c)return {none:true};c.scrollIntoView({block:'center'});return {text:(c.textContent||'').replace(/\\s+/g,' ').trim(),rect:(function(){var r=c.getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)];})()};})()");
check("P21 中文卡片：12月17日 – 1月31日 + 周二至周五…周一闭馆 + 免费/展览；不再只显示 1月31日 或 12:00", !card.none && card.text.includes("12月17日 – 1月31日") && card.text.includes("周二至周五 12:00–19:00") && card.text.includes("周六至周日 11:00–21:00") && card.text.includes("周一闭馆") && card.text.includes("免费") && card.text.includes("展览"), JSON.stringify({ none: card.none, text: (card.text || "").slice(0, 260), rect: card.rect }));
await sleep(400); await shot("p21_card_zh_1280.png");
let Z = await open("zh");
check("P21 中文详情：展期 12月17日 – 1月31日、免费、开放时间三语中文、分类展览", Z.title === "剪纸图案如何讲述一个民族的故事" && Z.text.includes("12月17日 – 1月31日") && Z.text.includes("周二至周五 12:00–19:00") && Z.text.includes("周六至周日 11:00–21:00") && Z.text.includes("周一闭馆") && Z.text.includes("免费") && Z.text.includes("展览") && Z.sd === "2026-12-17" && Z.d === "2027-01-31" && Z.e === "2027-01-31" && Z.f === 1 && Z.cat === "exhibition" && Z.p === "", JSON.stringify({ title: Z.title, text: Z.text.slice(0, 240), sd: Z.sd, d: Z.d, e: Z.e, f: Z.f, cat: Z.cat }));
await shot("p21_event_zh_1280.png");
let R = await open("ru");
check("P21 俄语详情：17 декабря – 31 января + Вт–Пт/Сб–Вс/Пн — выходной + Бесплатно/Выставка", R.text.includes("17 декабря – 31 января") && R.text.includes("Вт–Пт 12:00–19:00") && R.text.includes("Сб–Вс 11:00–21:00") && R.text.includes("Пн — выходной") && R.text.includes("Бесплатно") && R.text.includes("Выставка"), JSON.stringify({ title: R.title, text: R.text.slice(0, 250) }));
let E = await open("en");
check("P21 英语详情：December 17 – January 31 + Tue–Fri…Mon closed + Free/Exhibition", E.text.includes("December 17 – January 31") && E.text.includes("Tue–Fri 12:00–19:00") && E.text.includes("Sat–Sun 11:00–21:00") && E.text.includes("Mon closed") && /Free|Admission free/i.test(E.text) && /Exhibition/i.test(E.text), JSON.stringify({ title: E.title, text: E.text.slice(0, 250) }));
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 }); await sleep(700);
const M = await ev("({iw:innerWidth,docW:document.documentElement.scrollWidth,text:(document.getElementById('evOverlay')||{}).innerText||''})");
check("P21 390 手机：无页面横向溢出；开放时间仍完整", M.iw === 390 && M.docW <= 390 && M.text.includes("Tue–Fri 12:00–19:00 · Sat–Sun 11:00–21:00 · Mon closed"), JSON.stringify({ iw: M.iw, docW: M.docW, txt: M.text.replace(/\s+/g, " ").slice(0, 160) }));
await shot("p21_event_en_390.png");
check("P21 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
