// P10 票价更正回归：gck.by «Стеклянные браслеты Витебска» 不能显示“免费”；应是 3.00–5.00 BYN / 展览
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 180)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function go(w, h, mobile, qs, wait = 650) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Emulation.setTouchEmulationEnabled", { enabled: !!mobile, maxTouchPoints: 5 });
  await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html" + qs + (qs.includes("?") ? "&" : "?") + "_=" + Date.now() });
  for (let i = 0; i < 160; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(wait);
}
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p10_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
const EID = "974a45fde275b29cf64f";
await send("Page.bringToFront");

// 1) 中文：搜索玻璃手镯 → 卡片为收费展览
await go(390, 844, true, "?lang=zh&q=" + encodeURIComponent("玻璃手镯"));
const C = await ev(`(function(){var c=document.querySelector('.card[data-id="${EID}"]');if(!c)return {found:false,cards:document.querySelectorAll('#list .card').length};var pr=c.querySelector('.price');var cat=c.querySelector('.pill');return {found:true,cards:document.querySelectorAll('#list .card').length,title:c.querySelector('.card-title').textContent,price:pr?pr.textContent:'',freeStyle:pr?pr.classList.contains('free'):false,cat:cat?cat.textContent:'',catCls:cat?cat.className:'',desc:!!c.querySelector('.card-desc'),text:c.textContent.replace(/\\s+/g,' ').trim().slice(0,400),hasFree:/免费/.test(c.textContent)};})()`);
check("P10 中文卡片：玻璃手镯存在，价格 = 3.00–5.00 BYN，不是“免费”", C.found && C.cards === 1 && /3\.00–5\.00 BYN/.test(C.price) && !C.freeStyle && !C.hasFree, JSON.stringify(C));
check("P10 中文卡片：分类为“展览”（不再误标“音乐会”），且无“免费”说明文字", /展览/.test(C.cat) && /cat-exhibition/.test(C.catCls) && !C.desc && !/音乐会/.test(C.cat), JSON.stringify({cat: C.cat, cls: C.catCls, desc: C.desc}));
await shot("p10_card_390_zh.png");
// 2) 详情：价格与来源，无“免费”说明
await ev(`(function(){document.querySelector('.card[data-id="${EID}"] .card-title').click();return true;})()`); await sleep(650);
const D = await ev("(function(){var m=document.getElementById('evOverlay').querySelector('.ev-modal');var t=m.textContent.replace(/\\s+/g,' ').trim();return {open:!document.getElementById('evOverlay').hidden,title:document.getElementById('evTitle').textContent,desc:!!m.querySelector('.ev-desc'),hasPrice:/3\\.00–5\\.00 BYN/.test(t),hasFree:/免费/.test(t),hasSource:!!m.querySelector('a[href*=\"gck.by\"]'),text:t.slice(0,500)};})()");
check("P10 详情：3.00–5.00 BYN 可见、无免费说明、来源链接在", D.open && /玻璃手镯/.test(D.title) && D.hasPrice && !D.hasFree && !D.desc && D.hasSource, JSON.stringify({title: D.title, hasPrice: D.hasPrice, hasFree: D.hasFree, hasSource: D.hasSource, desc: D.desc, text: D.text.slice(0, 220)}));
await shot("p10_detail_390_zh.png");
await ev("document.getElementById('evClose').click(); true"); await sleep(450);

// 3) 免费筛选不应包含它；收费筛选应包含它
await go(390, 844, true, "?lang=zh&q=" + encodeURIComponent("玻璃手镯") + "&free=1");
const F = await ev("({cards:document.querySelectorAll('#list .card').length,empty:!document.getElementById('empty').hidden,has:!!document.querySelector('.card[data-id=\"" + EID + "\"]')})");
check("P10 “免费”筛选：玻璃手镯不再出现（0 张 + 空态）", F.cards === 0 && F.empty && !F.has, JSON.stringify(F));
await go(390, 844, true, "?lang=zh&q=" + encodeURIComponent("玻璃手镯") + "&free=0");
const P = await ev(`(function(){var c=document.querySelector('.card[data-id="${EID}"]');return {cards:document.querySelectorAll('#list .card').length,present:!!c,price:c?c.querySelector('.price').textContent:'',hasFree:c?/免费/.test(c.textContent):null};})()`);
check("P10 “收费”筛选：玻璃手镯出现，价格 3.00–5.00 BYN，无“免费”字样", P.cards === 1 && P.present && /3\.00–5\.00 BYN/.test(P.price) && P.hasFree === false, JSON.stringify(P));

// 4) 英文界面：不应出现 Free / Concert
await go(390, 844, true, "?lang=en&q=" + encodeURIComponent("glass bracelets"));
const E = await ev(`(function(){var c=document.querySelector('.card[data-id="${EID}"]');if(!c)return {found:false};var pr=c.querySelector('.price');var cat=c.querySelector('.pill');return {found:true,price:pr?pr.textContent:'',freeStyle:pr?pr.classList.contains('free'):false,cat:cat?cat.textContent:'',hasFree:/\\bFree\\b/i.test(c.textContent),text:c.textContent.replace(/\\s+/g,' ').trim().slice(0,240)};})()`);
check("P10 英文界面：3.00–5.00 BYN / Exhibition，无 Free / 不再误标 Concert", E.found && /3\.00–5\.00 BYN/.test(E.price) && !E.freeStyle && /Exhibition/i.test(E.cat) && !E.hasFree, JSON.stringify(E));

check("P10 全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
