// 第四轮：首页发现（快捷 chips / 新年横幅） + 活动详情弹窗（深链 / 日历 / 分享 / 行程）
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
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&r4=" + Date.now() });
await sleep(2800);
await ev("try{localStorage.clear();}catch(e){}; location.reload(); true");
await sleep(2400);

// ---------- 首页发现 ----------
const home = await ev(`(function(){
  var chips=Array.prototype.slice.call(document.querySelectorAll('#quickChips .qchip'));
  var c=document.querySelector('#list .card'); var cr=c.getBoundingClientRect();
  var q=document.querySelector('.quick-links'); var qr=q.getBoundingClientRect();
  var b=document.getElementById('nyBanner');
  return {innerW:window.innerWidth, docW:document.documentElement.scrollWidth, chips:chips.length, chipLabels:chips.map(function(x){return x.textContent.trim();}),
    bannerHidden:b.hidden, bannerText:b.textContent.replace(/\\s+/g,' ').trim(), cardTop:Math.round(cr.top), cardW:Math.round(cr.width),
    quickH:Math.round(qr.height), quickSW:q.scrollWidth, quickCW:q.clientWidth};
})()`);
check("手机端无横向溢出且首屏仍有活动", home.docW <= home.innerW && home.cardTop < 844 && home.cardW > 300 && home.cardW <= 370, JSON.stringify({cardTop: home.cardTop, cardW: home.cardW, docW: home.docW}));
    check("快捷发现 chips 齐全（10 个，含明日）", home.chips === 10 && home.chipLabels.some(x => /Новый год/.test(x)) && home.chipLabels.some(x => /Выходные/.test(x)) && home.chipLabels.some(x => /Завтра/.test(x)), home.chipLabels.join(" / "));
check("新年横幅默认展示且含数量", home.bannerHidden === false && /\d+/.test(home.bannerText), home.bannerText);
check("手机端快捷链接收成一行横滑", home.quickH <= 60 && home.quickSW > home.quickCW, `h=${home.quickH} sw=${home.quickSW} cw=${home.quickCW}`);

const nyCount = await ev("(function(){var m=document.getElementById('nyBannerGo').textContent.match(/(\\d+)/); return m?+m[1]:0;})()");
await ev("document.querySelector('#quickChips [data-qk=ny]').click(); true"); await sleep(800);
const ny = await ev(`(function(){
  var chips=Array.prototype.slice.call(document.querySelectorAll('#quickChips .qchip'));
  var on=chips.filter(function(x){return x.classList.contains('on');}).map(function(x){return x.getAttribute('data-qk');});
  var cards=Array.prototype.slice.call(document.querySelectorAll('#list .card'));
  var hit=cards.filter(function(c){return /новогод|новый год|рождеств|ёлк|елк|дед мороз|снегурочк|каникул|31 декабря|7 января/i.test(c.textContent);}).length;
  return {n:cards.length, hit:hit, on:on, bannerHidden:document.getElementById('nyBanner').hidden, count:document.getElementById('countLine').textContent, filterLabel:document.getElementById('filterToggleLabel').textContent};
})()`);
check("「Новый год」合集筛选生效并同步计数", ny.n > 10 && ny.n === nyCount && ny.hit >= Math.floor(ny.n * 0.85), JSON.stringify({n: ny.n, hit: ny.hit, bannerN: nyCount}));
check("合集激活时 chips/横幅/筛选摘要联动", ny.on.includes("ny") && ny.bannerHidden === true && /\(1\)/.test(ny.filterLabel), JSON.stringify({on: ny.on, bannerHidden: ny.bannerHidden, filter: ny.filterLabel}));
await ev("document.getElementById('filterToggle').click(); true"); await sleep(500);
check("合集显示在已选摘要中", /Новый год и Рождество/.test(await ev("document.getElementById('filterSummary').textContent")), await ev("document.getElementById('filterSummary').textContent"));
await ev("document.getElementById('filterClearAll').click(); true"); await sleep(700);
const cleared = await ev("(function(){return {bannerHidden:document.getElementById('nyBanner').hidden, on:document.querySelectorAll('#quickChips .qchip.on').length, cards:document.querySelectorAll('#list .card').length, clearRow:document.getElementById('filterClearRow').hidden};})()");
check("清除全部后恢复默认并重新显示新年横幅", cleared.bannerHidden === false && cleared.on === 0 && cleared.cards > 500 && cleared.clearRow === true, JSON.stringify(cleared));
// 横幅入口
await ev("document.getElementById('nyBannerBtn').click(); true"); await sleep(700);
check("点击横幅进入新年合集", (await ev("document.getElementById('nyBanner').hidden")) === true && (await ev("document.querySelectorAll('#list .card').length")) === nyCount);
await ev("document.getElementById('filterToggle').click(); true"); await sleep(300);
await ev("document.getElementById('filterClearAll').click(); true"); await sleep(600);
// 周末 / 免费 / 分类 chips
await ev("document.querySelector('#quickChips [data-qk=weekend]').click(); true"); await sleep(600);
const wk = await ev("(function(){return {n:document.querySelectorAll('#list .card').length, on:document.getElementById('quickChips').querySelector('.qchip.on').getAttribute('data-qk')};})()");
check("「Выходные」合集可用", wk.n > 10 && wk.on === "weekend", JSON.stringify(wk));
await ev("document.querySelector('#quickChips [data-qk=weekend]').click(); true"); await sleep(400);
await ev("document.querySelector('#quickChips [data-qk=free]').click(); true"); await sleep(600);
const fr = await ev("(function(){var cards=document.querySelectorAll('#list .card'); var pr=0; cards.forEach(function(c){if(c.querySelector('.price.free')) pr++;}); return {n:cards.length, free:pr, label:document.getElementById('countLine').textContent};})()");
check("「Бесплатно」chip 只显示免费活动", fr.n > 5 && fr.n === fr.free, JSON.stringify(fr));
await ev("document.querySelector('#quickChips [data-qk=free]').click(); true"); await sleep(500);
await ev("document.querySelector('#quickChips [data-qk=concert]').click(); true"); await sleep(600);
check("分类 chip「Концерты」生效", (await ev("document.querySelectorAll('#list .card').length")) > 20 && (await ev("document.querySelector('#quickChips .qchip.on').getAttribute('data-qk')")) === "concert");
await ev("document.getElementById('filterToggle').click(); true"); await sleep(300);
await ev("document.getElementById('filterClearAll').click(); true"); await sleep(600);

// ---------- 活动详情弹窗 ----------
const first = await ev("(function(){var c=document.querySelector('#list .card'); var a=c.querySelector('.card-title'); return {id:c.getAttribute('data-id'), title:a.textContent, href:a.getAttribute('href')};})()");
check("卡片标题链接为可分享深链", first.href.indexOf("?event=") === 0 && first.href.indexOf(first.id) > 0, first.href);
await ev("document.querySelector('#list .card .card-info').click(); true"); await sleep(600);
const mod = await ev(`(function(){
  var ov=document.getElementById('evOverlay'); var m=ov.querySelector('.ev-modal'); var r=m.getBoundingClientRect();
  return {hidden:ov.hidden, modalOpen:document.body.classList.contains('modal-open'), title:(document.getElementById('evTitle')||{}).textContent||'',
    top:Math.round(r.top), bottom:Math.round(r.bottom), left:Math.round(r.left), width:Math.round(r.width), innerH:window.innerHeight, innerW:window.innerWidth,
    desc:!!document.querySelector('.ev-desc'), srcHref:((document.querySelector('.ev-btn.primary')||{}).getAttribute||function(){return null;}).call(document.querySelector('.ev-btn.primary')||null,'href'),
    maps:document.querySelectorAll('.ev-maplink').length, buttons:Array.prototype.map.call(document.querySelectorAll('.ev-actions .ev-btn, .ev-share-row .ev-share-link'),function(b){return b.textContent.trim();}),
    url:location.search};
})()`);
check("点击卡片打开详情弹窗（底部抽屉）", mod.hidden === false && mod.modalOpen === true && mod.title === first.title && mod.url.indexOf("event=") >= 0, JSON.stringify({title: mod.title, url: mod.url}));
check("手机详情为底部抽屉且不溢出", mod.width <= mod.innerW && mod.bottom <= mod.innerH + 2 && mod.bottom >= mod.innerH - 80 && mod.top >= 0, JSON.stringify({top: mod.top, bottom: mod.bottom, width: mod.width}));
check("详情含来源/地图/操作按钮", mod.maps >= 1 && !!mod.srcHref && mod.buttons.length >= 4, mod.buttons.join(" | "));
// 含描述的活动：弹窗应展示描述
await ev("document.getElementById('evClose').click(); true"); await sleep(400);
const hasDesc = await ev("(function(){var c=Array.prototype.slice.call(document.querySelectorAll('#list .card')).find(function(x){return x.querySelector('.card-desc');}); if(!c) return false; c.querySelector('.card-info').click(); return true;})()");
await sleep(600);
const descOk = await ev("(function(){var d=document.querySelector('.ev-desc'); return d?d.textContent.trim().length:0;})()");
check("含描述的活动在弹窗中展示完整描述", hasDesc && descOk > 20, `descLen=${descOk}`);
await ev("document.getElementById('evClose').click(); true"); await sleep(400);
// 重新打开首个卡片以继续后续测试
await ev("document.querySelector('#list .card .card-info').click(); true"); await sleep(500);

// 日历 ICS
await ev(`(function(){
  window.__ics=''; window.__dl='';
  var o=URL.createObjectURL; URL.createObjectURL=function(b){ try{ b.text().then(function(t){window.__ics=t;}); }catch(e){} return o.call(URL,b); };
  var oc=HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click=function(){ window.__dl=this.download||''; };
  return true;
})()`);
await ev("document.getElementById('evIcsBtn').click(); true"); await sleep(700);
const ics = await ev("(function(){return {ics:window.__ics, dl:window.__dl};})()");
check("可添加到日历：生成有效 .ics", /BEGIN:VCALENDAR/.test(ics.ics) && /BEGIN:VEVENT/.test(ics.ics) && /SUMMARY:/.test(ics.ics) && /DTSTART/.test(ics.ics) && /\.ics$/.test(ics.dl), `file=${ics.dl} len=${ics.ics.length}`);

// 分享链接
const copied = await ev(`(function(){
  window.__copied='';
  try{ Object.defineProperty(navigator, 'clipboard', {value:{writeText:function(t){window.__copied=t; return Promise.resolve();}}, configurable:true}); }catch(e){}
  return true;
})()`);
await ev("document.getElementById('evShareBtn').click(); true"); await sleep(700);
const sh = await ev("(function(){return {copied:window.__copied, toast:document.getElementById('toast').textContent};})()");
check("分享按钮复制带活动 ID 的链接", sh.copied.indexOf("?event=") >= 0 && sh.copied.indexOf(first.id) >= 0 && sh.toast.length > 0, sh.copied);

// 弹窗内加入/移出行程
await ev("document.getElementById('evTripBtn').click(); true"); await sleep(700);
const trip1 = await ev("(function(){return {btn:document.getElementById('evTripBtn').textContent, tab:document.getElementById('tabTripBtn').textContent, stillOpen:!document.getElementById('evOverlay').hidden};})()");
check("详情弹窗内可加入行程且保持打开", /В маршруте/.test(trip1.btn) && /\(1\)/.test(trip1.tab) && trip1.stillOpen, JSON.stringify(trip1));
await ev("document.getElementById('evTripBtn').click(); true"); await sleep(700);
check("详情弹窗内可再次点击移出行程", !/\(1\)/.test(await ev("document.getElementById('tabTripBtn').textContent")));

// 语言切换同步弹窗
await ev("(function(){var s=document.getElementById('langSel'); s.value='zh'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(800);
const zhTitle = await ev("document.getElementById('evTitle').textContent");
check("弹窗打开时切语言标题同步", zhTitle !== first.title && zhTitle.length > 2, zhTitle.slice(0, 40));
await ev("(function(){var s=document.getElementById('langSel'); s.value='ru'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(800);

// ESC 关闭 + 清理 URL
await ev("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); true"); await sleep(500);
const closed = await ev("(function(){return {hidden:document.getElementById('evOverlay').hidden, modalOpen:document.body.classList.contains('modal-open'), url:location.search, title:document.title};})()");
check("ESC 关闭弹窗并清理 URL/滚动锁", closed.hidden === true && closed.modalOpen === false && closed.url.indexOf("event=") < 0, JSON.stringify(closed));

// 深链直接打开
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&event=" + first.id + "&dl=" + Date.now() });
await sleep(2600);
const dl = await ev("(function(){var ov=document.getElementById('evOverlay'); return {hidden:ov.hidden, title:(document.getElementById('evTitle')||{}).textContent||'', url:location.search};})()");
check("?event=深链直接打开对应活动详情", dl.hidden === false && dl.title === first.title, JSON.stringify({title: dl.title, hidden: dl.hidden}));
// 点遮罩关闭
await ev("document.getElementById('evOverlay').click(); true"); await sleep(400);
check("点击遮罩关闭弹窗", (await ev("document.getElementById('evOverlay').hidden")) === true);

// 深链页面刷新后的卡片点击 + 关闭按钮
await sleep(300);
await ev("document.querySelector('#list .card .card-title').click(); true"); await sleep(600);
check("点击卡片标题打开弹窗", (await ev("document.getElementById('evOverlay').hidden")) === false);
await ev("document.getElementById('evClose').click(); true"); await sleep(400);
check("关闭按钮可关闭", (await ev("document.getElementById('evOverlay').hidden")) === true);

// 页面加载 ?q= 搜索（SearchAction）
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&q=" + encodeURIComponent("Новый год") + "&sq=" + Date.now() });
await sleep(2400);
const sq = await ev("(function(){return {q:document.getElementById('q').value, n:document.querySelectorAll('#list .card').length, count:document.getElementById('countLine').textContent};})()");
check("?q= 搜索可直接进入结果（SearchAction）", sq.q === "Новый год" && sq.n > 0 && sq.n < 600, JSON.stringify(sq));

// ---------- 桌面端 ----------
await ev("try{localStorage.clear();}catch(e){}; true");
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=ru&d4=" + Date.now() });
await sleep(2600);
const d = await ev(`(function(){
  var c=document.querySelector('#list .card').getBoundingClientRect(); var qs=document.querySelector('.quick-links'); var q=qs.getBoundingClientRect();
  var b=document.getElementById('nyBanner'); var chips=document.querySelectorAll('#quickChips .qchip').length;
  return {docW:document.documentElement.scrollWidth, innerW:window.innerWidth, cardTop:Math.round(c.top), quickH:Math.round(q.height), quickSW:qs.scrollWidth, quickCW:qs.clientWidth, chips:chips, bannerHidden:b.hidden,
    ld:!!document.querySelector('script[type="application/ld+json"]'), canonical:(document.querySelector('link[rel=canonical]')||{}).href||''};
})()`);
check("桌面端无横向溢出且首屏可见活动", d.docW <= d.innerW && d.cardTop < 800, JSON.stringify({cardTop: d.cardTop, docW: d.docW}));
    check("桌面快捷链接完整展示（P1 换行、chips 与横幅正常）", d.quickH <= 110 && d.quickSW <= d.quickCW + 2 && d.chips === 10 && d.bannerHidden === false, JSON.stringify({quickH: d.quickH, quickSW: d.quickSW, quickCW: d.quickCW, chips: d.chips, banner: d.bannerHidden}));
check("SEO 结构化数据与 canonical 存在", d.ld && d.canonical === "https://byhd1.github.io/e/", d.canonical);
// 桌面弹窗居中（先点击卡片）
await ev("document.querySelector('#list .card .card-info').click(); true"); await sleep(600);
const dm = await ev("(function(){var m=document.querySelector('.ev-modal').getBoundingClientRect(); return {top:Math.round(m.top), bottom:Math.round(m.bottom), width:Math.round(m.width), innerH:window.innerHeight, innerW:window.innerWidth};})()");
check("桌面端详情弹窗居中且宽度合理", dm.width <= 680 && dm.top > 10 && dm.bottom < dm.innerH && dm.width > 500, JSON.stringify(dm));
const shot = await send("Page.captureScreenshot", { format: "png" });
fs.writeFileSync("tests/_round4_desktop_modal.png", Buffer.from(shot.result.data, "base64"));
await ev("document.getElementById('evClose').click(); true"); await sleep(400);
const shot2 = await send("Page.captureScreenshot", { format: "png" });
fs.writeFileSync("tests/_round4_desktop_home.png", Buffer.from(shot2.result.data, "base64"));

const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) console.log("失败项: " + bad.map(b => b.name).join("; "));
ws.close(); process.exit(bad.length ? 2 : 0);
