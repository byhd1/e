// UX 批次 3 回归：行程默认名随语言、隐藏 tab 延迟渲染、长列表 content-visibility、320/360 窄屏
import fs from "node:fs";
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
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&ux3=" + Date.now() });
await sleep(2800);
await ev("try{localStorage.clear();}catch(e){}; location.reload(); true");
await sleep(2400);

// 隐藏 tab 延迟渲染 + content-visibility
const init = await ev(`(function(){
  var dg=document.querySelector('.day-group');
  return {newN:document.querySelectorAll('#newList .card').length, infoN:document.querySelectorAll('#infoList .info-card').length,
    cv:dg?getComputedStyle(dg).contentVisibility:null, cards:document.querySelectorAll('#list .card').length};
})()`);
check("首屏不渲染隐藏的 New/Info 列表", init.newN === 0 && init.infoN === 0 && init.cards > 400, JSON.stringify(init));
check("日分组启用 content-visibility:auto", init.cv === "auto", init.cv);
await ev("document.getElementById('tabNewBtn').click(); true"); await sleep(700);
const newState = await ev("(function(){return {n:document.querySelectorAll('#newList .card').length, sec:!document.getElementById('newSection').hidden, empty:!document.getElementById('newEmpty').hidden};})()");
check("切到新活动时正常渲染（有今日新帖渲染卡片；凌晨暂无新帖时显示空态）", newState.sec && (newState.n > 0 || newState.empty), JSON.stringify(newState));
await ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(700);
check("切到法规时正常渲染", (await ev("document.querySelectorAll('#infoList .info-card').length")) >= 15, await ev("document.querySelectorAll('#infoList .info-card').length"));
await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(500);

// 行程默认名随语言
await ev("window.prompt=function(){return 'Моё путешествие';}; true");
await ev("try{localStorage.removeItem('be_trips_v1');}catch(e){}; true");
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(600);
await ev("document.querySelector('#tripSection [data-act=new-trip]').click(); true"); await sleep(700);
const nt = await ev(`(function(){var d=JSON.parse(localStorage.getItem('be_trips_v1')||'null'); var s=document.getElementById('tripSel'); return {stored:d?d.trips[0].title:null, sel:s?s.options[s.selectedIndex].text:null};})()`);
check("默认行程名不落库（存空串）且显示当前语言（与标签一致：Мой маршрут）", nt.stored === "" && nt.sel === "Мой маршрут", JSON.stringify(nt));
await ev("(function(){var s=document.getElementById('langSel'); s.value='zh'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(700);
check("切中文后默认行程名变「我的行程」（与标签一致）", (await ev("(function(){var s=document.getElementById('tripSel'); return s.options[s.selectedIndex].text;})()")) === "我的行程");
await ev("(function(){var s=document.getElementById('langSel'); s.value='en'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(700);
check("切英文后默认行程名变 My trip", (await ev("(function(){var s=document.getElementById('tripSel'); return s.options[s.selectedIndex].text;})()")) === "My trip");
// 自定义名称不随语言变化
await ev("window.prompt=function(){return 'Поездка в Гродно';}; true");
await ev("document.querySelector('#tripSection [data-act=rename-trip]').click(); true"); await sleep(700);
await ev("(function(){var s=document.getElementById('langSel'); s.value='zh'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(700);
check("自定义行程名切语言保持原样", (await ev("(function(){var s=document.getElementById('tripSel'); return s.options[s.selectedIndex].text;})()")) === "Поездка в Гродно");
// 旧数据默认名（俄语）在中文下也按当前语言显示
await ev(`(function(){var d={v:1,active:'t1',trips:[{id:'t1',title:'Моё путешествие',created:'2026-12-18',days:{}}]}; localStorage.setItem('be_trips_v1', JSON.stringify(d)); localStorage.setItem('be_lang_v2','zh'); location.reload(); return true;})()`);
await sleep(2400);
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(600);
check("旧默认名（Моё путешествие）在中文下显示「我的行程」（与标签一致）", (await ev("(function(){var s=document.getElementById('tripSel'); return s.options[s.selectedIndex].text;})()")) === "我的行程", await ev("(function(){var s=document.getElementById('tripSel'); return s?s.options[s.selectedIndex].text:null;})()"));
await ev("try{localStorage.clear();}catch(e){}; true");
await ev("(function(){var s=document.getElementById('langSel'); s.value='ru'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(500);

// 320 / 360 窄屏
for (const w of [360, 320]) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: 800, deviceScaleFactor: 2, mobile: true });
  await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&w=" + w + "&" + Date.now() }); await sleep(2400);
  const r = await ev(`(function(){
    var c=document.querySelector('#list .card'); var cr=c?c.getBoundingClientRect():null;
    var sb=document.querySelector('.searchbox').getBoundingClientRect(); var hit=document.elementFromPoint(sb.left+sb.width/2, sb.top+sb.height/2);
    var h=document.querySelector('.hero').getBoundingClientRect(); var tabs=document.getElementById('tabs').getBoundingClientRect();
    return {innerW:window.innerWidth, docW:document.documentElement.scrollWidth, cardW:cr?Math.round(cr.width):0, sbHit:hit?(hit.className||hit.tagName):null, heroH:Math.round(h.height), tabsW:Math.round(tabs.width), tabsH:Math.round(tabs.height)};
  })()`);
  check(`${w}px 无横向溢出且卡片自适应`, r.docW <= r.innerW && r.cardW > 250 && r.cardW <= w - 20, JSON.stringify(r));
  check(`${w}px 搜索框可见可点`, r.sbHit === "INPUT", r.sbHit);
}

// 桌面 meta / 首屏
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&meta=" + Date.now() }); await sleep(2400);
const dm = await ev(`(function(){var c=document.querySelector('#list .card').getBoundingClientRect(); return {desc:(document.querySelector('meta[name=description]')||{}).content||'', og:(document.querySelector('meta[property="og:title"]')||{}).content||'', theme:(document.querySelector('meta[name=theme-color]')||{}).content||'', cardTop:Math.round(c.top), docW:document.documentElement.scrollWidth, innerW:window.innerWidth};})()`);
check("元信息/OG 标签存在", dm.desc.length > 30 && dm.og.length > 5 && (dm.theme === "#FBFAF7" || dm.theme === "#fbfaf7"), dm.og);
check("桌面首屏可见活动且无溢出", dm.cardTop < 800 && dm.docW <= dm.innerW, `cardTop=${dm.cardTop}`);

const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) console.log("失败项: " + bad.map(b => b.name).join("; "));
ws.close(); process.exit(bad.length ? 2 : 0);
