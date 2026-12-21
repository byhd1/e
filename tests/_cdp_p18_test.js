// P18 统计看板三语：默认俄语、RU→EN→中文顺序、切换/记忆、门禁、无中文残留、390/RU+EN、只读不变
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const BASE = "http://127.0.0.1:8765/owner-b159195d.html";
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = []; let reqs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Network.requestWillBeSent") reqs.push(m.params.request.url); if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 160)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
async function waitDash() { for (let i = 0; i < 100; i++) { const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('#costDays tr').length>=2&&document.querySelectorAll('#qualityBars .qbar').length===4;})()").catch(() => false); if (ok) return true; await sleep(150); } return false; }
async function waitGate() { for (let i = 0; i < 60; i++) { const ok = await ev("(function(){var g=document.getElementById('gate');return !!g&&!g.hidden&&!!document.querySelector('#gate h2');})()").catch(() => false); if (ok) return true; await sleep(120); } return false; }
const geo = async () => ev("(function(){var out=[];var w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,null);var n;while(n=w.nextNode()){var p=n.parentElement;if(!p||p.closest('.lang-sw,script,style,noscript'))continue;if(/[\\u3400-\\u9fff]/.test(n.nodeValue))out.push((p.id||p.className||p.tagName)+':'+n.nodeValue.replace(/\\s+/g,' ').trim());}var at=[];document.querySelectorAll('[aria-label],[title],[placeholder]').forEach(function(e){if(e.closest('.lang-sw'))return;['aria-label','title','placeholder'].forEach(function(a){if(e.getAttribute(a)&&/[\\u3400-\\u9fff]/.test(e.getAttribute(a)))at.push(a+'='+e.getAttribute(a));});});return {left:out,attrs:at,lang:document.documentElement.lang,title:document.title,sw:Array.from(document.querySelectorAll('#langSw button')).map(function(b){return b.textContent+':'+b.className+':'+b.getAttribute('aria-pressed');}),h1:document.querySelector('.hello h1').textContent,cost:document.getElementById('costTitle').textContent,btop:document.getElementById('budgetTop').textContent,right:document.getElementById('budgetRight').textContent,llm:document.getElementById('qualityLlmSum').textContent,iw:innerWidth,docW:document.documentElement.scrollWidth};})()");
const abGet = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/get/")).length;
const abHit = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/hit/")).length;
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1050, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
// ---------- 1) fresh: clear storage, default must be Russian, gate translated ----------
await send("Page.navigate", { url: BASE + "?p18fresh=" + Date.now() }); await sleep(900); await ev("localStorage.clear(); sessionStorage.clear(); true");
await send("Page.navigate", { url: BASE + "?p18=" + Date.now() }); await sleep(1700); await waitGate(); reqs = [];
let G = await ev("(function(){return {lang:document.documentElement.lang,title:document.title,h2:document.querySelector('#gate h2').textContent,btn:document.getElementById('gateBtn').textContent,ph:document.getElementById('gateKey').placeholder,sw:Array.from(document.querySelectorAll('#langSw button')).map(function(b){return b.textContent+':'+b.className;}),left:0};})()");
const gCJK = await ev("(function(){var n=0,w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,null),x;while(x=w.nextNode()){var p=x.parentElement;if(p&&p.closest('.lang-sw,script,style'))continue;if(/[\\u3400-\\u9fff]/.test(x.nodeValue))n++;}return n;})()");
check("P18 默认俄语（无 lang / 无 localStorage）：lang=ru、标题与门禁均为俄语、无中文残留", G.lang === "ru" && G.title === "Статистика просмотров · Панель владельца" && G.h2 === "Закрытая панель владельца" && G.btn === "Открыть статистику" && G.ph === "Вставьте или введите ключ" && gCJK === 0, JSON.stringify(G).slice(0, 400));
check("P18 语言选择器顺序 RU → EN → 中文，默认 RU 激活", JSON.stringify(G.sw) === JSON.stringify(["RU:on", "EN:", "中文:"]), JSON.stringify(G.sw));
// wrong key -> Russian error
await ev("document.getElementById('gateKey').value='wrong-key'; document.getElementById('gateBtn').click(); true"); await sleep(600);
let errRu = await ev("document.getElementById('gateErr').textContent");
check("P18 俄语门禁错误提示已翻译", errRu === "Неверный ключ. Попробуйте ещё раз.", errRu);
// switch to EN at gate
await ev("document.querySelector('#langSw button[data-lang=en]').click(); true"); await sleep(1700); await waitGate();
let GE = await ev("(function(){return {lang:document.documentElement.lang,h2:document.querySelector('#gate h2').textContent,btn:document.getElementById('gateBtn').textContent,ph:document.getElementById('gateKey').placeholder,stored:localStorage.getItem('p12lang')};})()");
const geCJK = await ev("(function(){var n=0,w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,null),x;while(x=w.nextNode()){var p=x.parentElement;if(p&&p.closest('.lang-sw,script,style'))continue;if(/[\\u3400-\\u9fff]/.test(x.nodeValue))n++;}return n;})()");
check("P18 门禁切英文：EN 激活、英文门禁、记忆 p12lang=en、无中文残留", GE.lang === "en" && GE.h2 === "Private owner dashboard" && GE.btn === "Unlock stats" && GE.ph === "Paste or enter the access key" && GE.stored === "en" && geCJK === 0, JSON.stringify(GE));
await ev("document.getElementById('gateKey').value='wrong-key'; document.getElementById('gateBtn').click(); true"); await sleep(600);
let errEn = await ev("document.getElementById('gateErr').textContent");
check("P18 英语门禁错误提示已翻译", errEn === "Wrong access key. Please try again.", errEn);
// switch to RU at gate, unlock
await ev("document.querySelector('#langSw button[data-lang=ru]').click(); true"); await sleep(1700); await waitGate();
reqs = [];
await ev("document.getElementById('gateKey').value=" + JSON.stringify(ACC.key) + "; document.getElementById('gateBtn').click(); true"); await sleep(1900); await waitDash(); await sleep(500);
let R = await geo();
check("P18 俄语看板：RU 激活、标题/成本/预算/质量/地理均为俄语、无中文残留", R.lang === "ru" && R.title === "Статистика просмотров · Панель владельца" && R.h1 === "Просмотры страниц" && R.cost === "Расходы на работу сайта (ежедневные)" && R.btop.indexOf("Бюджет на сегодня") === 0 && R.llm.indexOf("Сегодня:") === 0 && R.left.length === 0 && R.attrs.length === 0 && R.sw[0].indexOf("RU:on") === 0, JSON.stringify({ left: R.left, attrs: R.attrs, sw: R.sw, h1: R.h1, cost: R.cost }));
check("P18/P33 俄语看板 5 个 Abacus /get（新增今日页面打开）、0 /hit，页面 390 前 1280 无横向溢出", abGet() === 5 && abHit() === 0 && R.docW <= R.iw + 1, `get=${abGet()} hit=${abHit()} docW=${R.docW}`);
await ev("document.getElementById('qualityTitle').scrollIntoView({block:'start'}); true"); await sleep(350); await shot("p18_ru_1280.png");
// switch to EN via button
await ev("document.querySelector('#langSw button[data-lang=en]').click(); true"); await sleep(1900); await waitDash(); await sleep(500);
let E = await geo();
check("P18 切英语：EN 激活、英文 UI、无中文残留、localStorage=en", E.lang === "en" && E.title === "Page views · Owner dashboard" && E.h1 === "Page views" && E.cost === "Operating costs (event site · daily)" && E.btop.indexOf("Today's budget") === 0 && E.llm.indexOf("Today:") === 0 && E.left.length === 0 && E.attrs.length === 0 && E.sw[1].indexOf("EN:on") === 0, JSON.stringify({ left: E.left, attrs: E.attrs, sw: E.sw, h1: E.h1 }));
let storedEn = await ev("localStorage.getItem('p12lang')"); check("P18 英语选择已记忆", storedEn === "en", storedEn);
await ev("document.getElementById('qualityTitle').scrollIntoView({block:'start'}); true"); await sleep(350); await shot("p18_en_1280.png");
// switch to ZH via button
await ev("document.querySelector('#langSw button[data-lang=zh]').click(); true"); await sleep(1900); await waitDash(); await sleep(300);
let Z = await ev("(function(){return {lang:document.documentElement.lang,title:document.title,h1:document.querySelector('.hello h1').textContent,cost:document.getElementById('costTitle').textContent,sw:Array.from(document.querySelectorAll('#langSw button')).map(function(b){return b.textContent+':'+b.className;}),stored:localStorage.getItem('p12lang')};})()");
check("P18 切中文：中文 UI、中文激活、localStorage=zh", Z.lang === "zh-CN" && Z.title === "浏览统计 · 站长看板" && Z.h1 === "网页浏览量" && Z.cost === "运营成本（活动网站 · 每日维护成本）" && Z.sw[2].indexOf("中文:on") === 0 && Z.stored === "zh", JSON.stringify(Z));
// back to RU and mobile 390
await ev("document.querySelector('#langSw button[data-lang=ru]').click(); true"); await sleep(1900); await waitDash();
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 }); await sleep(750);
let MR = await ev("({lang:document.documentElement.lang,iw:innerWidth,docW:document.documentElement.scrollWidth,bars:document.querySelectorAll('#qualityBars .qbar').length,cards:document.querySelectorAll('#costStats .cstat').length,sw:Array.from(document.querySelectorAll('#langSw button')).map(function(b){return b.textContent+':'+b.className;})})");
check("P18 俄语 390 手机：无横向溢出、4 覆盖条 + 4 卡、RU 激活", MR.lang === "ru" && MR.iw === 390 && MR.docW <= 390 && MR.bars === 4 && MR.cards === 4 && MR.sw[0].indexOf("RU:on") === 0, JSON.stringify(MR));
await ev("document.getElementById('qualityTitle').scrollIntoView({block:'start'}); true"); await sleep(350); await shot("p18_ru_390.png");
// EN mobile
await ev("document.querySelector('#langSw button[data-lang=en]').click(); true"); await sleep(1900); await waitDash(); await sleep(650);
let ME = await ev("({lang:document.documentElement.lang,iw:innerWidth,docW:document.documentElement.scrollWidth,bars:document.querySelectorAll('#qualityBars .qbar').length,cards:document.querySelectorAll('#costStats .cstat').length})");
check("P18 英语 390 手机：无横向溢出、4 覆盖条 + 4 卡", ME.lang === "en" && ME.iw === 390 && ME.docW <= 390 && ME.bars === 4 && ME.cards === 4, JSON.stringify(ME));
await ev("document.getElementById('qualityTitle').scrollIntoView({block:'start'}); true"); await sleep(350); await shot("p18_en_390.png");
check("P18 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
