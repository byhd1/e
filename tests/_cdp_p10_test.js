// P10/P38 票价回归：gck.by «Стеклянные браслеты Витебска» 2026-12-22 开幕当天免费、其他日期 3–5 BYN（P38 条件票价）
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

// P52：974a45 是 2026-12-22 单日活动；跨日过期后，P38 票价场景由 test_p38 静态守卫。
// 仍验证：搜索该标题在 zh/en 都不再出现旧卡或旧条件文案，页面无 JS 异常。
const liveData = JSON.parse(fs.readFileSync("site/data.json", "utf8"));
const liveEv = liveData.find(e => e.id === EID);
if (!liveEv) {
  await go(390, 844, true, "?lang=zh&q=" + encodeURIComponent("玻璃手镯"));
  const Z = await ev("({cards:document.querySelectorAll('#list .card').length,empty:!document.getElementById('empty').hidden,text:document.getElementById('list').textContent.slice(0,200)})");
  check("P10/P38 到期（2026-12-22 已过）：中文搜索不再出现玻璃手镯旧卡，显示空态", Z.cards === 0 && Z.empty && !/玻璃手镯/.test(Z.text), JSON.stringify(Z));
  await go(390, 844, true, "?lang=en&q=" + encodeURIComponent("glass bracelets"));
  const ZE = await ev("({cards:document.querySelectorAll('#list .card').length,empty:!document.getElementById('empty').hidden})");
  check("P10/P38 到期：英文搜索不再出现旧卡", ZE.cards === 0 && ZE.empty, JSON.stringify(ZE));
  check("P10 到期：数据源中不再包含 974a45（旧 P38 构建已跨日下线；静态守由 test_p38 承担）", !liveEv && liveData.length === 724, `events=${liveData.length}`);
  check("P10 到期路径全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
  const n = results.filter(r => r.ok).length;
  console.log(`\n==== ${n}/${results.length} 通过（到期路径） ====`);
  if (n !== results.length) process.exit(1);
  ws.close(); process.exit(0);
}

// 1) 中文：搜索玻璃手镯 → 卡片为开幕当天免费 + 条件说明，分类为展览
await go(390, 844, true, "?lang=zh&q=" + encodeURIComponent("玻璃手镯"));
const C = await ev(`(function(){var c=document.querySelector('.card[data-id="${EID}"]');if(!c)return {found:false,cards:document.querySelectorAll('#list .card').length};var pr=c.querySelector('.price');var cat=c.querySelector('.pill');return {found:true,cards:document.querySelectorAll('#list .card').length,title:c.querySelector('.card-title').textContent,price:pr?pr.textContent:'',freeStyle:pr?pr.classList.contains('free'):false,cat:cat?cat.textContent:'',catCls:cat?cat.className:'',desc:!!c.querySelector('.card-desc'),text:c.textContent.replace(/\\s+/g,' ').trim().slice(0,400),hasFree:/免费/.test(c.textContent)};})()`);
check("P10/P38 中文卡片：玻璃手镯存在，开幕当天价格“免费”，附其他日期 3–5 BYN 说明", C.found && C.cards === 1 && C.price === "免费" && C.freeStyle && C.hasFree && /12月22日开幕当天免费；其他日期 3–5 BYN/.test(C.text), JSON.stringify(C));
check("P10/P38 中文卡片：分类为“展览”（不再误标“音乐会”），且该场无活动描述", /展览/.test(C.cat) && /cat-exhibition/.test(C.catCls) && !C.desc && !/音乐会/.test(C.cat), JSON.stringify({cat: C.cat, cls: C.catCls, desc: C.desc}));
await shot("p10_card_390_zh.png");
// 2) 详情：免费 + 条件说明 + 来源
await ev(`(function(){document.querySelector('.card[data-id="${EID}"] .card-title').click();return true;})()`); await sleep(650);
const D = await ev("(function(){var m=document.getElementById('evOverlay').querySelector('.ev-modal');var t=m.textContent.replace(/\\s+/g,' ').trim();return {open:!document.getElementById('evOverlay').hidden,title:document.getElementById('evTitle').textContent,desc:!!m.querySelector('.ev-desc'),hasPrice:/3\\.00–5\\.00 BYN/.test(t),hasFree:/免费/.test(t),hasSource:!!m.querySelector('a[href*=\"gck.by\"]'),text:t.slice(0,500)};})()");
check("P10/P38 详情：免费徽标 + 12月22日开幕当天免费/其他日期 3–5 BYN 说明 + 来源链接", D.open && /玻璃手镯/.test(D.title) && D.hasFree && /12月22日开幕当天免费；其他日期 3–5 BYN/.test(D.text) && !D.desc && D.hasSource, JSON.stringify({title: D.title, hasPrice: D.hasPrice, hasFree: D.hasFree, hasSource: D.hasSource, desc: D.desc, text: D.text.slice(0, 260)}));
await shot("p10_detail_390_zh.png");
await ev("document.getElementById('evClose').click(); true"); await sleep(450);

// 3) P38 语义：当天免费 → 免费筛选包含它；收费筛选不包含
await go(390, 844, true, "?lang=zh&q=" + encodeURIComponent("玻璃手镯") + "&free=1");
const F = await ev("({cards:document.querySelectorAll('#list .card').length,empty:!document.getElementById('empty').hidden,has:!!document.querySelector('.card[data-id=\"" + EID + "\"]')})");
check("P10/P38 “免费”筛选：开幕当天免费的玻璃手镯出现（1 张）", F.cards === 1 && !F.empty && F.has, JSON.stringify(F));
await go(390, 844, true, "?lang=zh&q=" + encodeURIComponent("玻璃手镯") + "&free=0");
const P = await ev(`(function(){var c=document.querySelector('.card[data-id="${EID}"]');return {cards:document.querySelectorAll('#list .card').length,present:!!c,price:c?c.querySelector('.price').textContent:'',hasFree:c?/免费/.test(c.textContent):null};})()`);
check("P10/P38 “收费”筛选：玻璃手镯不出现（其他日期票价不改变 12-22 当天免费）", P.cards === 0 && !P.present, JSON.stringify(P));

// 4) 英文界面：Free + 条件说明 / Exhibition，不再误标 Concert
await go(390, 844, true, "?lang=en&q=" + encodeURIComponent("glass bracelets"));
const E = await ev(`(function(){var c=document.querySelector('.card[data-id="${EID}"]');if(!c)return {found:false};var pr=c.querySelector('.price');var cat=c.querySelector('.pill');return {found:true,price:pr?pr.textContent:'',freeStyle:pr?pr.classList.contains('free'):false,cat:cat?cat.textContent:'',hasFree:/\\bFree\\b/i.test(c.textContent),text:c.textContent.replace(/\\s+/g,' ').trim().slice(0,240)};})()`);
check("P10/P38 英文界面：Free + “Free on 22 December (opening day); 3–5 BYN on other days” / Exhibition", E.found && E.price === "Free" && E.freeStyle && /Exhibition/i.test(E.cat) && /Free on 22 December \(opening day\); 3–5 BYN on other days/.test(E.text) && !/Concert/i.test(E.cat), JSON.stringify(E));

check("P10 全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
