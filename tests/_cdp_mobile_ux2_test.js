// 移动端/桌面端 UX 批次 2 回归：搜索限定活动页、新活动网格、行程空态 CTA、筛选清除、空态、RTL、展示一致性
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
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&u2=" + Date.now() });
await sleep(2800);
await ev("try{localStorage.clear();}catch(e){}; location.reload(); true");
await sleep(2400);

// 搜索只在活动页
await ev("document.getElementById('tabNewBtn').click(); true"); await sleep(900);
const nw = await ev(`(function(){
  var cards=document.querySelectorAll('#newList .card'); var c=cards[0];
  var r=c?c.getBoundingClientRect():null; var par=c?c.parentNode:null;
 return {n:cards.length, cardW:r?Math.round(r.width):0, disp:par?getComputedStyle(par).display:null,
 cols:par?getComputedStyle(par).gridTemplateColumns:null, searchDisp:getComputedStyle(document.querySelector('.searchbox')).display,
 noSearch:document.querySelector('.controls').classList.contains('no-search'),
 emptyShown:!document.getElementById('newEmpty').hidden, secShown:!document.getElementById('newSection').hidden};
})()`);
check("新活动页：有今日新帖时用 1 列网格；暂无新帖时显示空态（不溢出）", nw.emptyShown ? (nw.secShown && nw.n === 0) : (nw.disp === "grid" && nw.cardW > 300 && nw.cardW <= 370), JSON.stringify(nw));
check("非活动页隐藏搜索框", nw.searchDisp === "none" && nw.noSearch === true, `disp=${nw.searchDisp} noSearch=${nw.noSearch}`);
await ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(500);
check("法规页也隐藏搜索框", (await ev("getComputedStyle(document.querySelector('.searchbox')).display")) === "none");
await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(700);
const evp = await ev(`(function(){var s=document.querySelector('.searchbox'); var sb=s.getBoundingClientRect(); var hit=document.elementFromPoint(sb.left+sb.width/2, sb.top+sb.height/2); return {disp:getComputedStyle(s).display, hit:hit?(hit.className||hit.tagName):null, noSearch:document.querySelector('.controls').classList.contains('no-search')};})()`);
check("回到活动页搜索恢复可见可点", evp.disp !== "none" && evp.hit === "INPUT" && evp.noSearch === false, JSON.stringify(evp));

// 展示一致性：场馆不重复城市、来源无中文、价格带 BYN
const misc = await ev(`(function(){
  var out={dupVenue:0, cnSrc:0, noByn:0, samples:[]};
  Array.from(document.querySelectorAll('#list .card')).forEach(function(c){
    var info=c.querySelector('.card-info'); var txt=info?info.textContent.replace(/\\s+/g,' '):'';
    var m=txt.match(/([А-ЯЁ][^·]{3,})\\s*·\\s*([А-ЯЁ][а-яё-]+)/);
    if(m && m[1].trim().toLowerCase().endsWith(m[2].trim().toLowerCase())) out.dupVenue++;
    var src=c.querySelector('.src'); if(src && /[\\u4e00-\\u9fff]/.test(src.textContent)) out.cnSrc++;
    var pr=c.querySelector('.price'); if(pr && /^(?:от\\s*)?\\d/.test(pr.textContent) && pr.textContent.indexOf('BYN')<0) out.noByn++;
  });
  var sample=Array.from(document.querySelectorAll('#list .card')).find(function(c){var pr=c.querySelector('.price'); return pr && pr.textContent.indexOf('BYN')>=0;});
  out.samples.push(sample?sample.querySelector('.price').textContent:'');
  return out;
})()`);
check("卡片场馆不重复显示城市", misc.dupVenue === 0, `dup=${misc.dupVenue}`);
check("来源名不再混入中文", misc.cnSrc === 0, `cn=${misc.cnSrc}`);
check("无币种价格补 BYN", misc.noByn === 0, `noByn=${misc.noByn} sample=${misc.samples[0]}`);

// 行程空态 CTA 提前
await ev("try{localStorage.removeItem('be_trips_v1');}catch(e){}; true");
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(800);
const te = await ev(`(function(){
  var emp=document.getElementById('tripEmpty'); var go=document.getElementById('tripGoBtn'); var g=document.querySelector('.trip-guide'); var tl=document.getElementById('tripLinksWrap');
  return {cls:document.getElementById('tripSection').className, hidden:emp.hidden, emptyTop:Math.round(emp.getBoundingClientRect().top), goTop:Math.round(go.getBoundingClientRect().top), goBottom:Math.round(go.getBoundingClientRect().bottom), guideTop:Math.round(g.getBoundingClientRect().top), toolsTop:Math.round(tl.getBoundingClientRect().top), innerH:window.innerHeight};
})()`);
check("触发行程空态样式与首屏 CTA", /trip-is-empty/.test(te.cls) && te.hidden === false && te.goBottom < te.innerH, JSON.stringify(te));
check("空态时引导与工具排在 CTA 之后", te.guideTop > te.goTop && te.toolsTop > te.guideTop, `go=${te.goTop} guide=${te.guideTop} tools=${te.toolsTop}`);
// 加入活动后：P6 起引导收起，把首屏还给行程；搜索添加框继续在顶部
await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(600);
await ev("document.querySelector('#list .trip-add').click(); true"); await sleep(700);
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(700);
check("有行程后引导收起、顶部搜索添加仍在", !(await ev("document.getElementById('tripSection').classList.contains('trip-is-empty')")) && (await ev("getComputedStyle(document.querySelector('.trip-guide')).display")) === "none" && (await ev("!!document.getElementById('tripSearch').offsetParent")));
await ev("document.querySelector('#tripSection [data-act=remove]').click(); true"); await sleep(500);
await ev("try{localStorage.removeItem('be_trips_v1');}catch(e){}; true");

// 筛选展开：周期行横排 + 清除全部
await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(600);
await ev("document.getElementById('filterToggle').click(); true"); await sleep(600);
const fr = await ev(`(function(){var rr=document.querySelector('.frow.range-row').getBoundingClientRect(); var cr=document.getElementById('filterClearRow'); return {rangeH:Math.round(rr.height), clearHidden:cr.hidden, panelH:Math.round(document.getElementById('eventFilters').getBoundingClientRect().height)};})()`);
check("移动端日期周期行横排（高度 <110px）", fr.rangeH < 110, `rangeH=${fr.rangeH} panelH=${fr.panelH}`);
check("无筛选时清除全部行隐藏", fr.clearHidden === true);
const cy = await ev(`(function(){var b=Array.from(document.querySelectorAll('#cityChips .chip')).find(function(x){return x.textContent.indexOf('Минск')===0;}); if(b){b.click(); return true;} return false;})()`);
await sleep(700);
const cl = await ev(`(function(){var cr=document.getElementById('filterClearRow'); return {hidden:cr.hidden, summary:document.getElementById('filterSummary').textContent, btn:document.getElementById('filterClearAll').textContent, label:document.getElementById('filterToggleLabel').textContent};})()`);
check("筛选后显示已选摘要与清除按钮", cy && cl.hidden === false && cl.summary.indexOf("Минск") >= 0 && cl.btn === "Сбросить фильтры", JSON.stringify(cl));
await ev("document.getElementById('filterClearAll').click(); true"); await sleep(800);
check("清除全部恢复默认（搜索清空、筛选行隐藏、卡片恢复）", (await ev("document.getElementById('filterClearRow').hidden")) === true && (await ev("document.getElementById('q').value")) === "" && (await ev("document.querySelectorAll('#list .card').length")) > 400, await ev("document.getElementById('countLine').textContent"));

// 无结果空态：清除 CTA、隐藏 CSV
await ev("(function(){var q=document.getElementById('q'); q.value='zzzzqqq'; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()"); await sleep(800);
const em = await ev(`(function(){var b=document.getElementById('emptyClearBtn'); var csv=document.getElementById('csvLink'); var e=document.getElementById('empty'); return {emptyHidden:e.hidden, btnHidden:b.hidden, btn:b.textContent, csv:getComputedStyle(csv).display};})()`);
check("无结果空态提供清除全部按钮且隐藏 CSV", em.emptyHidden === false && em.btnHidden === false && em.btn === "Сбросить фильтры" && em.csv === "none", JSON.stringify(em));
await ev("document.getElementById('emptyClearBtn').click(); true"); await sleep(800);
check("空态清除按钮恢复活动列表", (await ev("document.getElementById('empty').hidden")) === true && (await ev("document.querySelectorAll('#list .card').length")) > 400);
// 收起筛选
await ev("document.getElementById('filterToggle').click(); true"); await sleep(500);

// 语言与 RTL
await ev("(function(){var s=document.getElementById('langSel'); s.value='dv'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(700);
check("Dhivehi 正确使用 RTL", (await ev("document.documentElement.dir")) === "rtl", await ev("document.documentElement.lang"));
await ev("(function(){var s=document.getElementById('langSel'); s.value='en'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(700);
check("切英文后清除按钮本地化", (await ev("document.getElementById('filterToggle').click(); true")) === true && (await ev("document.getElementById('filterClearRow').hidden")) === true);
await ev("document.getElementById('filterToggle').click(); true"); await sleep(300);
await ev("(function(){var s=document.getElementById('langSel'); s.value='ru'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(600);
const s1 = await send("Page.captureScreenshot", { format: "png" });
fs.writeFileSync("tests/_mobile_ux2_regression.png", Buffer.from(s1.result.data, "base64"));

// 桌面端：新活动网格
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&u2d=" + Date.now() });
await sleep(2500);
await ev("try{localStorage.removeItem('be_filters_collapsed');}catch(e){}; true");
await ev("document.getElementById('tabNewBtn').click(); true"); await sleep(800);
const dn = await ev(`(function(){
var cards=document.querySelectorAll('#newList .card'); if(!cards.length) return {n:0, emptyShown:!document.getElementById('newEmpty').hidden, secShown:!document.getElementById('newSection').hidden, docW:document.documentElement.scrollWidth, innerW:window.innerWidth};
  var c=cards[0]; var par=c.parentNode; var r=c.getBoundingClientRect();
  return {n:cards.length, disp:getComputedStyle(par).display, cols:getComputedStyle(par).gridTemplateColumns.split(' ').length, cardW:Math.round(r.width), docW:document.documentElement.scrollWidth, innerW:window.innerWidth};
})()`);
check("桌面端新活动页：有多条时多列网格；暂无新帖时显示空态且不溢出", dn.n === 0 ? (dn.emptyShown && dn.secShown && dn.docW <= dn.innerW) : (dn.n > 0 && dn.disp === "grid" && dn.cols >= 2 && dn.docW <= dn.innerW), JSON.stringify(dn));

const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) console.log("失败项: " + bad.map(b => b.name).join("; "));
ws.close(); process.exit(bad.length ? 2 : 0);
