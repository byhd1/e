// 移动端/桌面端 UX 回归：卡片不溢出、搜索框可见、快捷链接横滑、筛选默认收起、首屏可见活动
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
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&ux=" + Date.now() });
await sleep(3000);
await ev("try{localStorage.removeItem('be_filters_collapsed'); localStorage.removeItem('be_trips_v1');}catch(e){}; location.reload(); true");
await sleep(2500);

const m = await ev(`(function(){
  var c=document.querySelector('#list .card'); var r=c?c.getBoundingClientRect():null;
  var sb=document.querySelector('.searchbox').getBoundingClientRect();
  var hit=document.elementFromPoint(sb.left+sb.width/2, sb.top+sb.height/2);
  var q=document.querySelector('.quick-links'); var qr=q.getBoundingClientRect();
  var fp=document.getElementById('eventFilters'); var fh=document.getElementById('filterHead');
  return {innerW:window.innerWidth, docW:document.documentElement.scrollWidth, cardW:r?Math.round(r.width):0, cardTop:r?Math.round(r.top):9999,
    sbTop:Math.round(sb.top), sbHit:hit?(hit.className||hit.tagName):null,
    quickH:Math.round(qr.height), quickSW:q.scrollWidth, quickCW:q.clientWidth,
    filterCls:fp.className, filterH:Math.round(fp.getBoundingClientRect().height),
    filterHeadTop:Math.round(fh.getBoundingClientRect().top), listTop:Math.round(document.getElementById('list').getBoundingClientRect().top),
    filterAria:document.getElementById('filterToggle').getAttribute('aria-expanded'), qAria:document.getElementById('q').getAttribute('aria-label')};
})()`);
check("手机端无横向溢出", m.docW <= m.innerW, `docW=${m.docW} innerW=${m.innerW}`);
check("手机端卡片宽度正常（≤370px，不再 602px）", m.cardW > 300 && m.cardW <= 370, `cardW=${m.cardW}`);
check("搜索框未被 hero 遮挡（中心点命中 input）", m.sbHit === "INPUT", m.sbHit);
check("快捷链接收成一行横向滚动", m.quickH <= 60 && m.quickSW > m.quickCW, `h=${m.quickH} sw=${m.quickSW} cw=${m.quickCW}`);
check("筛选默认收起", /collapsed/.test(m.filterCls) && m.filterH === 0 && m.filterAria === "false", `${m.filterCls} aria=${m.filterAria}`);
check("首屏可看到第一张活动卡片", m.cardTop < 844 && m.listTop < 700, `listTop=${m.listTop} cardTop=${m.cardTop}`);
check("搜索框有无障碍标签", !!m.qAria, m.qAria);
const s1 = await send("Page.captureScreenshot", { format: "png" });
fs.writeFileSync("tests/_mobile_ux_regression.png", Buffer.from(s1.result.data, "base64"));

// 搜索可用
await ev("var q=document.getElementById('q'); q.value='Минск'; q.dispatchEvent(new Event('input',{bubbles:true})); true");
await sleep(700);
check("手机端搜索生效", (await ev("document.getElementById('list').textContent")).length > 50 && (await ev("document.getElementById('countLine').textContent")).length > 0, await ev("document.getElementById('countLine').textContent"));
await ev("document.getElementById('clearBtn').click(); true"); await sleep(500);

// 展开筛选并选城市
await ev("document.getElementById('filterToggle').click(); true"); await sleep(600);
check("点击后筛选展开", /filter-rows/.test(await ev("document.getElementById('eventFilters').className")) && (await ev("document.getElementById('filterToggle').getAttribute('aria-expanded')")) === "true");
const cityOk = await ev(`(function(){var btns=Array.from(document.querySelectorAll('#cityChips .chip')); var b=btns.find(function(x){return x.textContent.indexOf('Минск')===0;}); if(b){b.click(); return true;} return false;})()`);
await sleep(700);
const afterCity = await ev("(function(){return {label:document.getElementById('filterToggleLabel').textContent, count:document.getElementById('countLine').textContent};})()");
check("手机端城市筛选生效且显示计数", cityOk && /\(1\)|1/.test(afterCity.label), JSON.stringify(afterCity));
await ev("document.getElementById('filterToggle').click(); true"); await sleep(500);
// 取消筛选（重新展开→点全部）
await ev("document.getElementById('filterToggle').click(); true"); await sleep(400);
await ev("(function(){var b=Array.from(document.querySelectorAll('#cityChips .chip')).find(function(x){return x.textContent.indexOf('全部')===0;}); if(b) b.click(); return true;})()");
await sleep(500);
await ev("document.getElementById('filterToggle').click(); true"); await sleep(400);

// 卡片加入行程（toggle）
const firstId = await ev("document.querySelector('#list .trip-add').getAttribute('data-eid')");
const sel = '.trip-add[data-eid="' + firstId + '"]';
await ev("document.querySelector('" + sel + "').click(); true"); await sleep(700);
check("手机端卡片可加入行程", (await ev("document.getElementById('tabTripBtn').textContent")).includes("(1)"), await ev("document.getElementById('tabTripBtn').textContent"));
check("加入行程后卡片仍不溢出", (await ev("document.documentElement.scrollWidth")) <= 390);
await ev("document.querySelector('" + sel + "').click(); true"); await sleep(600);
check("再次点击取消加入", !(await ev("document.getElementById('tabTripBtn').textContent")).includes("("));
await ev("try{localStorage.clear();}catch(e){}; true");

// 桌面端
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&dx=" + Date.now() });
await sleep(2500);
const d = await ev(`(function(){
  var c=document.querySelector('#list .card'); var r=c?c.getBoundingClientRect():null;
  var fp=document.getElementById('eventFilters');
  return {innerW:window.innerWidth, docW:document.documentElement.scrollWidth, cardW:r?Math.round(r.width):0, cardTop:r?Math.round(r.top):9999,
    filterCls:fp.className, columns:getComputedStyle(document.getElementById('list').querySelector('.grid')).gridTemplateColumns.split(' ').length};
})()`);
check("桌面端无横向溢出", d.docW <= d.innerW, `docW=${d.docW} innerW=${d.innerW}`);
check("桌面端筛选默认收起、首屏可见活动卡", /collapsed/.test(d.filterCls) && d.cardTop < 800, `cardTop=${d.cardTop} cls=${d.filterCls}`);
check("桌面端多列布局正常", d.columns >= 2, `columns=${d.columns}`);
const s2 = await send("Page.captureScreenshot", { format: "png" });
fs.writeFileSync("tests/_desktop_ux_regression.png", Buffer.from(s2.result.data, "base64"));

const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) console.log("失败项: " + bad.map(b => b.name).join("; "));
ws.close(); process.exit(bad.length ? 2 : 0);
