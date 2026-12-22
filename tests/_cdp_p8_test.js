// P8 晚间体验回归：时间感知排序/折叠、明日 chip、回顶、详情完整日期（390+1280）
import fs from "fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 180)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable");
const results = [];
function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function go(w, h, mobile, qs, wait = 500) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Emulation.setTouchEmulationEnabled", { enabled: !!mobile, maxTouchPoints: 5 });
  await send("Network.setCacheDisabled", { cacheDisabled: true });
  await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html" + qs + (qs.includes("?") ? "&" : "?") + "_=" + Date.now() });
  for (let i = 0; i < 160; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(wait);
}
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p8_audit/after/" + n, Buffer.from(r.result.data, "base64")); }

await send("Page.bringToFront");
await go(390, 844, true, "?lang=zh");
await ev("try{localStorage.clear();}catch(e){}; true");
await go(390, 844, true, "?lang=zh");

// ---------- A. 时间感知：分组、计数、角标、折叠 ----------
const A = await ev(`(function(){
  var g=document.querySelector('#list .day-group'); var now=window.__p8Now;
  var cards=Array.from(document.querySelectorAll('#list .card')); var top=Array.from(g.querySelectorAll(':scope > .grid > .card'));
  var by={}; cards.forEach(function(c){var w=c.getAttribute('data-when')||'?'; by[w]=(by[w]||0)+1;});
  ['ongoing','upcoming','allday','multiday','ended'].forEach(function(k){ if(by[k]==null) by[k]=0; });
  var ds=Array.from(g.querySelectorAll(':scope > details.day-ended'));
  var first=top[0]||cards[0];
  return {now:now, today:g.getAttribute('data-date'), total:cards.length, groups:document.querySelectorAll('#list .day-group').length, top:top.length, by:by,
    first:{t:first?first.querySelector('.card-title').textContent:'',w:first?first.getAttribute('data-when'):'',tm:first?first.querySelector('.card-info span').textContent.trim():''},
    details:ds.map(function(d){return {cls:d.className,open:d.open,sum:d.querySelector('summary').textContent.trim(),n:d.querySelectorAll('.card').length};}),
    endedOutside:Array.from(document.querySelectorAll('#list .card[data-when=ended]')).filter(function(c){return !c.closest('details.day-ended');}).length,
    endedWithPastBadge:Array.from(document.querySelectorAll('#list .card[data-when=ended]')).filter(function(c){return c.classList.contains('is-past') && c.querySelector('.when-badge.past');}).length,
    ongoingWithNowBadge:Array.from(document.querySelectorAll('#list .card[data-when=ongoing]')).filter(function(c){return !!c.querySelector('.when-badge.now');}).length,
    wrongNow:Array.from(document.querySelectorAll('#list .card[data-when=ended] .when-badge.now')).length,
    topEnded:top.filter(function(c){return c.getAttribute('data-when')==='ended';}).length,
    firstDayGroupData:g.getAttribute('data-date')};
})()`);
const sum = Object.values(A.by).reduce((a, b) => a + b, 0);
check("P8 全部卡片仍保留在 DOM（折叠不丢卡，默认 total 一致）", A.total === sum && A.total > 580 && A.top + (A.details[0]?.n || 0) + (A.details[1]?.n || 0) === (A.by.ongoing + (A.by.upcoming || 0) + A.by.allday + A.by.multiday + A.by.ended), JSON.stringify({total: A.total, top: A.top, details: A.details.map(d => d.n), by: A.by}));
check("P8 今天首卡不再是已结束活动（按当前时刻自动把进行中/稍后放前面）", A.first.w !== "ended" && A.first.tm && A.topEnded === 0, JSON.stringify(A.first));
check("P8 正在进行/已结束角标与 data-when 对得上", A.endedOutside === 0 && A.endedWithPastBadge === A.by.ended && A.ongoingWithNowBadge === A.by.ongoing && A.wrongNow === 0, JSON.stringify({ended: A.by.ended, endedBadge: A.endedWithPastBadge, ongoing: A.by.ongoing, ongoingBadge: A.ongoingWithNowBadge}));
const multiD = A.details.find(d => /day-multi/.test(d.cls));
const endedD = A.details.find(d => !/day-multi/.test(d.cls));
const multiFoldOk = A.by.multiday ? (!!multiD && !multiD.open && multiD.n === A.by.multiday && /多日/.test(multiD.sum)) : !multiD;
const endedFoldOk = A.by.ended ? (!!endedD && !endedD.open && endedD.n === A.by.ended && /结束/.test(endedD.sum)) : !endedD;
check("P8 多日活动收入「持续进行」折叠、已结束（若有）收入「今天已结束」折叠，默认收起", multiFoldOk && endedFoldOk, JSON.stringify({by: A.by, details: A.details}));
check("P8 首屏可见卡=今日活跃（进行中/即将开始/无时间），折叠后下一日紧接其后", A.top === A.by.ongoing + (A.by.upcoming || 0) + A.by.allday && A.top > 0 && A.firstDayGroupData === A.today, JSON.stringify({top: A.top, today: A.today, now: A.now}));

// 折叠内容初始不可见，展开后可见（“今天已结束”只在当前时刻存在已结束活动时出现；凌晨时段会没有）
if (endedD) {
  const beforeOpen = await ev("(function(){var d=document.querySelector('.day-ended:not(.day-multi)'); var c=d.querySelector('.card'); function vis(x){return x.checkVisibility?x.checkVisibility({checkVisibilityCSS:true,checkOpacity:true}):(x.offsetParent!==null&&x.getBoundingClientRect().height>0);} return {hidden:!vis(c), h:Math.round(d.getBoundingClientRect().height)};})()");
  await ev("document.querySelector('.day-ended:not(.day-multi) summary').click(); true"); await sleep(400);
  const afterOpen = await ev("(function(){var d=document.querySelector('.day-ended:not(.day-multi)'); var c=d.querySelector('.card'); function vis(x){return x.checkVisibility?x.checkVisibility({checkVisibilityCSS:true,checkOpacity:true}):(x.offsetParent!==null&&x.getBoundingClientRect().height>0);} return {open:d.open, hidden:!vis(c), h:Math.round(c.getBoundingClientRect().height), w:c.querySelector('.when-badge.past')?c.querySelector('.when-badge.past').textContent:''};})()");
  check("P8 「今天已结束」默认收起；点击摘要展开后卡片可见且带“已结束”", beforeOpen.hidden && afterOpen.open && !afterOpen.hidden && afterOpen.h > 80 && /结束/.test(afterOpen.w), JSON.stringify({beforeOpen, afterOpen}));
  await shot("p8_ended_open_390_zh.png");
  await ev("document.querySelector('.day-ended:not(.day-multi) summary').click(); true"); await sleep(300);
} else {
  check("P8 当前时段没有已结束活动 → 不生成「今天已结束」折叠（正确）", A.by.ended === 0, JSON.stringify(A.by));
}
if (multiD) {
  await ev("document.querySelector('.day-multi summary').click(); true"); await sleep(400);
  const multiOpen = await ev("(function(){var d=document.querySelector('.day-multi'); var c=d.querySelector('.card'); function vis(x){return x.checkVisibility?x.checkVisibility({checkVisibilityCSS:true,checkOpacity:true}):(x.offsetParent!==null&&x.getBoundingClientRect().height>0);} return {open:d.open, hidden:!vis(c), when:c.getAttribute('data-when'), badge:!!c.querySelector('.when-badge'), h:Math.round(c.getBoundingClientRect().height)};})()");
  check("P8 「持续进行的多日活动」点击展开：多日卡可见且不误标已结束/正在进行", multiOpen.open && !multiOpen.hidden && multiOpen.when === "multiday" && multiOpen.badge === false && multiOpen.h > 80, JSON.stringify(multiOpen));
  await shot("p8_multi_open_390_zh.png");
} else {
  check("P8 当前时段没有可折叠的多日活动（跳过展开断言）", A.by.multiday === 0, JSON.stringify(A.by));
}
// close both again
await ev("document.querySelectorAll('.day-ended summary').forEach(function(s){ if(s.parentElement.open) s.click(); }); true"); await sleep(300);
await shot("p8_today_collapsed_390_zh.png");

// ---------- B. 明日快捷 chip ----------
const q0 = await ev("(function(){var b=document.querySelector('#quickChips [data-qk=tomorrow]'); return {n:document.querySelectorAll('#quickChips .qchip').length, has:!!b, label:b?b.textContent.trim():''};})()");
await ev("document.querySelector('#quickChips [data-qk=tomorrow]').click(); true"); await sleep(650);
const tomorrow = await ev("(function(){var d=new Date(Date.now()+3*3600*1000+86400000); return d.toISOString().slice(0,10);})()");
const q1 = await ev("(function(){var g=document.querySelector('#list .day-group'); var tg=document.querySelector('#list .day-group[data-date=\"" + tomorrow + "\"]'); var on=Array.from(document.querySelectorAll('#quickChips .qchip.on')).map(function(x){return x.getAttribute('data-qk');}); return {date:g?g.getAttribute('data-date'):'', cards:document.querySelectorAll('#list .card').length, on:on, hasTomorrow:!!tg, tomorrowCards:tg?tg.querySelectorAll('.card').length:0, tomorrowTop:tg?Math.round(tg.getBoundingClientRect().top):9999, first:document.querySelector('#list .card-title')?document.querySelector('#list .card-title').textContent:'', firstWhen:document.querySelector('#list .card')?document.querySelector('#list .card').getAttribute('data-when'):''};})()");
check("P8 新增「明天」快捷 chip（共 10 个；点击后直接滚到明天组，包含进行中多日活动）", q0.n === 10 && q0.has && /明天|明日/.test(q0.label) && q1.hasTomorrow && q1.tomorrowCards > 0 && q1.on.includes("tomorrow") && Math.abs(q1.tomorrowTop) < 90 && q1.tomorrowCards < q1.cards, JSON.stringify({q0, q1, tomorrow}));
await shot("p8_tomorrow_chip_390_zh.png");
await ev("document.querySelector('#quickChips [data-qk=tomorrow]').click(); true"); await sleep(600);
const q2 = await ev("(function(){var g=document.querySelector('#list .day-group'); return {date:g?g.getAttribute('data-date'):'', cards:document.querySelectorAll('#list .card').length, on:document.querySelectorAll('#quickChips .qchip.on').length};})()");
check("P8 再点「明日」恢复全部未来活动（不留在明日筛选）", q2.date === A.today && q2.cards === A.total && q2.on === 0, JSON.stringify(q2));
await sleep(1300); // 等 scrollToListTop 的平滑滚动结束，避免和下面的滚动测量竞争
await sleep(400); // 等取消「明日」后的 scrollToListTop 平滑滚动稳定
await ev("window.scrollTo(0, 0); true"); await sleep(450); // P43 工具卡让列表顶部下移；回到页面顶部再验“顶部隐藏”

// ---------- C. 回到顶部 ----------
const top0 = await ev("({hidden:document.getElementById('toTop').hidden, y:Math.round(scrollY)})");
await ev("window.scrollTo(0, 3600); true"); await sleep(500);
const top1 = await ev("(function(){var b=document.getElementById('toTop'); var r=b.getBoundingClientRect(); return {hidden:b.hidden, y:Math.round(scrollY), h:Math.round(r.height), w:Math.round(r.width), txt:b.textContent.replace(/\\s+/g,' ').trim(), title:b.title};})()");
await shot("p8_totop_visible_390_zh.png");
await ev("document.getElementById('toTop').click(); true"); await sleep(1400);
const top2 = await ev("({y:Math.round(scrollY), hidden:document.getElementById('toTop').hidden})");
check("P8 回顶按钮：顶部隐藏，下滚后出现（44px 可点），点击回到顶部并再次隐藏", top0.hidden === true && top1.hidden === false && top1.h >= 44 && top1.w >= 44 && /回到顶部/.test(top1.txt) && top2.y < 80 && top2.hidden === true, JSON.stringify({top0, top1, top2}));

// ---------- D. 详情弹窗完整日期（不再只有“20:45”） ----------
// 数据随时间变化：优先挑“带具体时间”的卡片（若当天只剩全天活动，则退回第一张并单独校验无时间也可接受）
await ev("(function(){var gs=Array.from(document.querySelectorAll('#list .day-group'));var c=null,g=null;for(var i=0;i<gs.length&&!c;i++){var cs=Array.from(gs[i].querySelectorAll(':scope > .grid > .card'));for(var j=0;j<cs.length;j++){var tx=(cs[j].querySelector('.card-info')||{}).textContent||'';if(/\\d{1,2}:\\d{2}/.test(tx)){c=cs[j];g=gs[i];break;}}}if(!c){g=gs[0];c=gs[0].querySelector(':scope > .grid > .card');}window.__p8PickDay=g.getAttribute('data-date');c.querySelector('.card-title').click();return true;})()"); await sleep(600);
const md = await ev("(function(){var b=document.querySelector('#evOverlay .ev-row b');var t=window.__p1Test;var day=window.__p8PickDay;var s=document.querySelector('#evOverlay .ev-status .when-badge');return {open:!document.getElementById('evOverlay').hidden, text:b?b.textContent:'', day:day, date:t.date(day), wd:t.weekday(day), status:s?s.textContent:''};})()");
check("P8 详情弹窗时间行显示完整日期+星期+时间", md.open && !!md.day && md.text.includes(md.date) && md.text.includes(md.wd) && /\d{1,2}:\d{2}/.test(md.text), JSON.stringify(md));
await shot("p8_modal_date_390_zh.png");
await ev("document.getElementById('evClose').click(); true"); await sleep(300);

// ---------- E. 1280 桌面 ----------
await go(1280, 900, false, "?lang=zh");
const D = await ev("(function(){var g=document.querySelector('#list .day-group');var c=document.querySelector('#list .grid > .card');return {docW:document.documentElement.scrollWidth,innerW:innerWidth,today:g.getAttribute('data-date'),firstWhen:c.getAttribute('data-when'),firstTm:c.querySelector('.card-info span').textContent.trim(),topCards:g.querySelectorAll(':scope > .grid > .card').length,details:g.querySelectorAll(':scope > details.day-ended').length,cards:document.querySelectorAll('#list .card').length};})()");
check("P8 1280 桌面无横向溢出、今日折叠与首卡一致", D.docW <= D.innerW + 1 && D.today === A.today && D.firstWhen !== "ended" && D.details === A.details.length && D.cards === A.total, JSON.stringify(D));
await ev("window.scrollTo(0, 3200); true"); await sleep(500);
const T = await ev("({hidden:document.getElementById('toTop').hidden})");
check("P8 桌面回顶按钮同样出现", T.hidden === false, JSON.stringify(T));
await ev("window.scrollTo(0, 0); true"); await sleep(300);
await shot("p8_home_1280_zh.png");

check("全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs));
fs.writeFileSync("p8_audit/metrics/p8_visual_metrics.json", JSON.stringify({ ts: new Date().toISOString(), A, q0, q1, q2, top0, top1, top2, md, D, errs }, null, 2));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
