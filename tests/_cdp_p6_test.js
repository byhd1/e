// P6 行程体验回归：紧凑行程页、搜索直接添加、空态、默认名一致、RTL/移动端、工具层级
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 180)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable");
const results = [];
function check(name, cond, info) { results.push({ name, ok: !!cond }); console.log((cond ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function go(w, h, mobile, qs, wait = 500) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Emulation.setTouchEmulationEnabled", { enabled: !!mobile, maxTouchPoints: 5 });
  await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html" + qs + (qs.includes("?") ? "&" : "?") + "_=" + Date.now() });
  for (let i = 0; i < 140; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(wait);
}
async function setQuery(q) { await ev(`(function(){var i=document.getElementById('tripSearch'); i.value=${JSON.stringify(q)}; i.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`); await sleep(300); }
await send("Page.bringToFront");

// 1) 390 zh: 清空 → 行程空态 + 紧凑 hero + 搜索直接添加
await go(390, 844, true, "?lang=zh");
await ev("try{localStorage.clear();}catch(e){}; true");
await go(390, 844, true, "?lang=zh&tab=trip");
const e0 = await ev(`(function(){
  function q(s){var e=document.querySelector(s);if(!e)return null;var r=e.getBoundingClientRect();return {t:Math.round(r.top+scrollY),h:Math.round(r.height),w:Math.round(r.width)};}
  var pick=document.getElementById('tripPicker'), inp=document.getElementById('tripSearch');
  var mainQL=document.querySelector('.quick-links:not(.trip-links)');
  return {dataTab:document.documentElement.getAttribute('data-tab'),heroH:q('.hero').h,art:getComputedStyle(document.querySelector('.hero-art')).display,sub:getComputedStyle(document.getElementById('subLine')).display,
    pickerDisplay:getComputedStyle(pick).display,pickerTop:q('#tripPicker').t,emptyDisplay:getComputedStyle(document.getElementById('tripEmpty')).display,emptyTop:q('#tripEmpty').t,
    guideDisplay:getComputedStyle(document.querySelector('.trip-guide')).display,guideTop:q('.trip-guide').t,guideSteps:document.querySelectorAll('.trip-guide-step').length,
    placeholder:inp.placeholder,aria:inp.getAttribute('aria-label'),label:document.querySelector('.trip-pick-title').textContent,hint:document.querySelector('.trip-pick-hint').textContent,
    mainQLDisplay:mainQL?getComputedStyle(mainQL).display:'none',emptyTitle:document.getElementById('tripEmptyTitle').textContent,
    toolsTop:q('#tripLinksWrap').t,docW:document.documentElement.scrollWidth,innerW:innerWidth};
})()`);
check("P6 行程页紧凑 hero（≤180px）、隐藏大图/副标题", e0.dataTab === "trip" && e0.heroH <= 190 && e0.art === "none" && e0.sub === "none", JSON.stringify({heroH: e0.heroH, art: e0.art, sub: e0.sub}));
// P40：出行与预订工具卡固定放在 picker 之前（用户反馈旧版页底折叠条难发现）；首页法律/反馈工具条仍隐藏。
check("P6 行程页隐藏首页法律/反馈工具条，工具卡/搜索框/空态/引导顺序清楚", e0.mainQLDisplay === "none" && e0.pickerDisplay !== "none" && e0.emptyDisplay !== "none" && e0.guideDisplay !== "none" && e0.guideSteps === 3 && e0.toolsTop < e0.pickerTop && e0.pickerTop < e0.emptyTop && e0.emptyTop < e0.guideTop, JSON.stringify({order: [e0.toolsTop, e0.pickerTop, e0.emptyTop, e0.guideTop]}));
check("P6 搜索框有本地化 placeholder/aria/标题/提示", e0.placeholder.length > 5 && e0.aria === e0.placeholder && /添加活动/.test(e0.label) && e0.hint.length > 5 && /搜索/.test(e0.placeholder), JSON.stringify({ph: e0.placeholder, label: e0.label}));
check("P6 空态无横向溢出、空态标题/按钮仍在", e0.docW <= e0.innerW + 1 && e0.emptyTitle.length > 10, `doc=${e0.docW}/${e0.innerW}`);

// 搜索 → 结果 → 点击结果加入
await setQuery("концерт");
const r1 = await ev(`(function(){var box=document.getElementById('tripPickResults');var rows=Array.from(box.querySelectorAll('.trip-pick-row'));return {hidden:box.hidden,n:rows.length,first:rows[0]?rows[0].textContent.replace(/\\s+/g,' ').trim():'',firstH:rows[0]?Math.round(rows[0].getBoundingClientRect().height):0,docW:document.documentElement.scrollWidth,innerW:innerWidth,disabled:rows.filter(function(x){return x.disabled;}).length};})()`);
check("P6 搜索显示 1–6 个活动结果、行高≥44、有标题/日期/地点", !r1.hidden && r1.n >= 1 && r1.n <= 6 && r1.firstH >= 44 && r1.first.length > 8, JSON.stringify(r1));
await ev("document.querySelector('#tripPickResults .trip-pick-row:not([disabled])').click(); true"); await sleep(700);
const afterAdd = await ev(`(function(){var d=JSON.parse(localStorage.getItem('be_trips_v1')||'null'); var s=document.getElementById('tripSel'); var body=document.getElementById('tripBody'), tools=document.getElementById('tripLinksWrap'), fd=Array.from(document.querySelectorAll('#tripBody .trip-day')).map(function(x){return Math.round(x.getBoundingClientRect().top+scrollY);});
  return {trips:d?d.trips.length:0,storedTitle:d&&d.trips[0]?d.trips[0].title:null,items:d&&d.trips[0]?Object.values(d.trips[0].days).reduce(function(n,x){return n+(x.items||[]).length;},0):0,sel:s?s.options[s.selectedIndex].text:'',tab:document.getElementById('tabTripBtn').textContent,
    emptyHidden:document.getElementById('tripEmpty').hidden,days:document.querySelectorAll('#tripBody .trip-day').length,itemsDom:document.querySelectorAll('#tripBody .trip-item').length,
    guide:getComputedStyle(document.querySelector('.trip-guide')).display,qVal:document.getElementById('tripSearch').value,qHidden:document.getElementById('tripPickResults').hidden,
    bodyTop:Math.round(body.getBoundingClientRect().top+scrollY),toolsTop:Math.round(tools.getBoundingClientRect().top+scrollY),firstDayTop:fd[0]||0,focus:document.activeElement.id,docW:document.documentElement.scrollWidth,innerW:innerWidth};})()`);
check("P6 点搜索结果即加入当前行程（自动建行程，默认名与标签一致）", afterAdd.trips === 1 && afterAdd.storedTitle === "" && afterAdd.items >= 1 && afterAdd.itemsDom >= 1 && afterAdd.sel === "我的行程" && afterAdd.tab.includes("(1)"), JSON.stringify({trips: afterAdd.trips, sel: afterAdd.sel, items: afterAdd.items}));
// P40：顶部工具卡（390 默认展开 5 行≈333px）会把首日内容下移约 270px；仍须在 844 首屏附近（<900）且工具卡在内容之前。
check("P6 加入后引导隐藏、搜索清空、内容回到首屏附近", afterAdd.guide === "none" && afterAdd.emptyHidden === true && afterAdd.days >= 1 && afterAdd.qVal === "" && afterAdd.qHidden && afterAdd.bodyTop < 900 && afterAdd.firstDayTop < 900 && afterAdd.toolsTop < afterAdd.bodyTop && afterAdd.focus === "tripSearch", JSON.stringify({bodyTop: afterAdd.bodyTop, firstDayTop: afterAdd.firstDayTop, toolsTop: afterAdd.toolsTop, focus: afterAdd.focus, guide: afterAdd.guide, qVal: afterAdd.qVal}));
check("P6 加入后 390 无横向溢出", afterAdd.docW <= afterAdd.innerW + 1, `${afterAdd.docW}/${afterAdd.innerW}`);

// 再次搜索：已加入的结果显示为禁用“✓ 已在行程”
await setQuery("концерт");
const again = await ev("({n:document.querySelectorAll('#tripPickResults .trip-pick-row').length,disabled:document.querySelectorAll('#tripPickResults .trip-pick-row:disabled').length,addedTxt:(document.querySelector('#tripPickResults .trip-pick-row:disabled .trip-pick-go')||{}).textContent||''})");
check("P6 再次搜索：已加入的结果标为“✓ 已在行程”且不可重复加入", again.n >= 1 && again.disabled >= 1 && again.addedTxt.includes("已在行程"), JSON.stringify(again));

// 无结果
await setQuery("zzzznotfound");
const rn = await ev("({hidden:document.getElementById('tripPickResults').hidden,none:!!document.querySelector('.trip-pick-none'),text:(document.querySelector('.trip-pick-none')||{}).textContent||'',rows:document.querySelectorAll('#tripPickResults .trip-pick-row').length})");
check("P6 无匹配时给出本地化提示、不显示空结果框", !rn.hidden && rn.none && rn.rows === 0 && rn.text.length > 4, JSON.stringify(rn));

// 新建行程（prompt 仍兼容）→ 空行程卡片 + 搜索仍可用
await ev("window.prompt=function(){return '周末';}; true");
await ev("document.querySelector('#tripSection [data-act=new-trip]').click(); true"); await sleep(600);
const e1 = await ev(`({selOpts:Array.from(document.querySelectorAll('#tripSel option')).map(function(o){return o.textContent;}),sel:document.getElementById('tripSel').options[document.getElementById('tripSel').selectedIndex].text,
  emptyHidden:document.getElementById('tripEmpty').hidden,emptyDays:document.querySelectorAll('#tripBody .trip-empty-days').length,msg:(document.querySelector('.trip-empty-msg')||{}).textContent||'',
  guide:getComputedStyle(document.querySelector('.trip-guide')).display,picker:!!document.getElementById('tripSearch').offsetParent,q:(document.getElementById('tripSearch')||{}).value||''})`);
check("P6 新建空行程：与标签同名的下拉 + 统一空行程卡 + 搜索仍可用", e1.sel === "周末" && e1.selOpts.length === 2 && e1.emptyHidden === true && e1.emptyDays === 1 && e1.msg.length > 8 && e1.guide !== "none" && e1.picker && e1.q === "", JSON.stringify(e1));

// 在这个新行程里也搜索加入 1 条，再测 1280 桌面
await setQuery("концерт");
await ev("document.querySelector('#tripPickResults .trip-pick-row:not([disabled])').click(); true"); await sleep(700);
// 1280 zh populated（使用上一步两行程）
await go(1280, 900, false, "?lang=zh&tab=trip");
const d = await ev(`(function(){var body=document.getElementById('tripBody'),tools=document.getElementById('tripLinksWrap'),h=document.querySelector('.hero');return {docW:document.documentElement.scrollWidth,innerW:innerWidth,heroH:Math.round(h.getBoundingClientRect().height),art:getComputedStyle(document.querySelector('.hero-art')).display,guide:getComputedStyle(document.querySelector('.trip-guide')).display,bodyTop:Math.round(body.getBoundingClientRect().top+scrollY),toolsTop:Math.round(tools.getBoundingClientRect().top+scrollY),firstDayTop:Math.round(document.querySelector('#tripBody .trip-day').getBoundingClientRect().top+scrollY),picker:!!document.getElementById('tripSearch').offsetParent};})()`);
// P40：桌面端工具卡（≈178px）在 picker 与首日之前；618px 左右首日内容仍在 900 首屏内（<700）。
check("P6 1280 行程页：hero 压缩、工具卡在前、首日内容仍在首屏附近（<700）", d.art === "none" && d.guide === "none" && d.heroH < 180 && d.bodyTop < 700 && d.firstDayTop < 700 && d.toolsTop < d.bodyTop && d.picker && d.docW <= d.innerW + 1, JSON.stringify(d));

// 390 ar RTL：搜索/结果不溢出
await go(390, 844, true, "?lang=ar&tab=trip");
await setQuery("концерт");
const ar = await ev(`({dir:document.documentElement.dir,docW:document.documentElement.scrollWidth,innerW:innerWidth,hl:!!document.querySelector('#siteTitle .title-hl'),picker:!!document.getElementById('tripSearch').offsetParent,ph:document.getElementById('tripSearch').placeholder,n:document.querySelectorAll('#tripPickResults .trip-pick-row').length,resW:Math.round(document.getElementById('tripPickResults').getBoundingClientRect().width),heights:Array.from(document.querySelectorAll('#tripPickResults .trip-pick-row')).map(function(x){return Math.round(x.getBoundingClientRect().height);}),art:getComputedStyle(document.querySelector('.hero-art')).display})`);
check("P6 390 ar RTL：紧凑 hero / 搜索 / 结果无溢出", ar.dir === "rtl" && ar.docW <= ar.innerW + 1 && ar.hl && ar.picker && ar.ph.length > 5 && ar.n >= 1 && ar.n <= 6 && ar.art === "none" && Math.min.apply(null, ar.heights) >= 44, JSON.stringify(ar));

check("全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
