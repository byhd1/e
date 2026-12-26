// P5 视觉润色回归：暖纸天光 hero、标题高亮、日期胶囊、官方 CTA、移动工具条、无回归（本地 8765 + Chrome 9222）
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text || "").slice(0, 160)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable");
const results = [];
function check(name, cond, info) { results.push({ name, ok: !!cond }); console.log((cond ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function go(w, h, mobile, qs, wait = 450) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html" + qs + "&_=" + Date.now() });
  for (let i = 0; i < 120; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(wait);
}
await send("Page.bringToFront");
// 旧套件单独重跑时，上一轮测试可能把筛选面板展开态留在 localStorage（be_filters_collapsed=0），
// 会让首卡位置下移而误报；P5 只关心默认视觉，先清一次本地存储再重载。
await go(1280, 900, false, "?lang=ru");
await ev("try{localStorage.clear();}catch(e){};true");

// 1) Desktop 1280 ru: hero 天光、标题高亮、描边 art、日期胶囊、蓝色 CTA、卡片阴影
await go(1280, 900, false, "?lang=ru");
const d = await ev(`(function(){
  var h=document.querySelector('.hero'), art=document.querySelector('.hero-art'), h1=document.getElementById('siteTitle'), hl=h1.querySelector('.title-hl');
  var hcs=getComputedStyle(h), acs=getComputedStyle(art,'::before'), h1cs=getComputedStyle(hl||h1);
  var dh=document.querySelector('.day-head .dh-date'), dcs=getComputedStyle(dh);
  var ny=document.getElementById('nyBannerGo'), nycs=getComputedStyle(ny);
  var c=document.querySelector('#list .card'), ccs=getComputedStyle(c), cbefore=getComputedStyle(c,'::before');
  var r=c.getBoundingClientRect(), ar=art.getBoundingClientRect();
  return {lang:document.documentElement.lang,docW:document.documentElement.scrollWidth,innerW:innerWidth,cardTop:Math.round(r.top),cardSvg:document.querySelectorAll('#list .card svg').length,all:document.querySelectorAll('*').length,
    langs:(window.__p1Test&&window.__p1Test.langs||[]).length,title:h1.textContent,hl:!!hl,
    heroBg:hcs.backgroundImage.slice(0,90),artW:Math.round(ar.width),artDisplay:getComputedStyle(art).display,artBefore:acs.content,artBeforeW:acs.width,
    hlBg:h1cs.backgroundImage.slice(0,64),dhBg:dcs.backgroundImage.slice(0,64),dhRadius:dcs.borderRadius,dhH:Math.round(dh.getBoundingClientRect().height),
    nyBg:nycs.backgroundColor,nyColor:nycs.color,cardShadow:ccs.boxShadow,cardRadius:ccs.borderRadius,cardBefore:cbefore.content,
    imgs:document.querySelectorAll('img').length,ext:[...document.querySelectorAll('script[src],link[rel=stylesheet],img[src]')].length};
})()`);
check("P5 桌面 hero 天光渐变 + 标题高亮 + 光晕 art", d.heroBg.indexOf("gradient") >= 0 && d.hl && d.hlBg.indexOf("gradient") >= 0 && d.artDisplay !== "none" && d.artW > 150 && d.artBefore !== "none" && d.artBeforeW !== "0px", JSON.stringify({heroBg: d.heroBg, hl: d.hl, artW: d.artW, artBefore: d.artBefore}));
check("P5 标题高亮不改变文本/76 语种", d.title === "Календарь событий Беларуси" && d.langs === 76, `${d.title} / langs=${d.langs}`);
check("P5 日期胶囊 + 蓝色 CTA + 卡片纸张阴影", d.dhBg.indexOf("gradient") >= 0 && parseFloat(d.dhRadius) >= 8 && d.dhH >= 28 && d.nyBg === "rgb(79, 102, 218)" && d.nyColor === "rgb(255, 255, 255)" && d.cardShadow !== "none" && parseFloat(d.cardRadius) >= 14 && d.cardBefore === '""', JSON.stringify({dhBg: d.dhBg.slice(0, 30), dhH: d.dhH, nyBg: d.nyBg, nyColor: d.nyColor, cardRadius: d.cardRadius, cardShadow: d.cardShadow.slice(0, 60)}));
check("P5 桌面首屏仍有活动（<980；P35 日期条 + P42 多日横幅后）、无溢出、无外链/卡片 SVG", d.cardTop < 980 && d.docW <= d.innerW + 1 && d.cardSvg === 0 && d.imgs === 0 && d.ext === 0 && d.all < 17000, `cardTop=${d.cardTop}, docW=${d.docW}/${d.innerW}, svg=${d.cardSvg}, DOM=${d.all}`);

// 2) Mobile 390 ru: art 隐藏、标题高亮、工具条 dock、日期胶囊、卡片仍首屏可见
await go(390, 844, true, "?lang=ru");
// P47：手机端工具卡默认折叠；先点开再检查 P43 完整卡片契约
await ev("document.getElementById('svcToggle').click(); true"); await sleep(300);
const m = await ev(`(function(){
  var art=document.querySelector('.hero-art'), hl=document.querySelector('#siteTitle .title-hl');
  var q=document.querySelector('.quick-links:not(.trip-links)'), qcs=getComputedStyle(q), qr=q.getBoundingClientRect();
  var svc=document.getElementById('svcBox'), scs=getComputedStyle(svc), sh=document.querySelector('.svc-head');
  var dh=document.querySelector('.day-head .dh-date'), dcs=getComputedStyle(dh);
  var c=document.querySelector('#list .card').getBoundingClientRect();
  return {dir:document.documentElement.dir,docW:document.documentElement.scrollWidth,innerW:innerWidth,art:getComputedStyle(art).display,hl:!!hl,
    qOverflow:qcs.overflowX,qH:Math.round(qr.height),qW:Math.round(qr.width),
    svcBorder:scs.borderTopWidth?parseFloat(scs.borderTopWidth):0,svcBg:scs.backgroundImage.slice(0,40),svcHead:sh?getComputedStyle(sh).display:'none',svcTitle:(document.getElementById('svcTitle')||{}).textContent||'',
    svcVis:[].filter.call(document.querySelectorAll('#svcBox .quick-links .qlink'),function(a){return a.getClientRects().length>0;}).length,
    dhBg:dcs.backgroundImage.slice(0,40),cardTop:Math.round(c.top),cardW:Math.round(c.width),all:document.querySelectorAll('*').length};
})()`);
// P43: 手机端快捷跳转从横向裁切条改为带标题的完整卡片（11 个链接全部换行可见）
check("P5 390 ru：art 隐藏、高亮存在、P43 出行与预订工具卡完整可见、无溢出", m.dir === "ltr" && m.art === "none" && m.hl && m.svcBorder >= 1 && m.svcHead === "flex" && m.svcBg.indexOf("gradient") >= 0 && m.svcTitle.length >= 4 && m.svcVis === 11 && m.qOverflow === "visible" && m.qH >= 300 && m.qH <= 560 && m.docW <= m.innerW + 1, JSON.stringify(m));
check("P5 390 ru：日期胶囊可读、卡片仍在 P43 工具卡与 P42 横幅之后（<1530）、DOM 不膨胀", m.dhBg.indexOf("gradient") >= 0 && m.cardTop < 1530 && m.cardW > 300 && m.all < 17000, `cardTop=${m.cardTop}, w=${m.cardW}, DOM=${m.all}`);

// 3) Arabic RTL: 高亮标题/日期胶囊不破坏布局
await go(390, 844, true, "?lang=ar");
const a = await ev("({dir:document.documentElement.dir,docW:document.documentElement.scrollWidth,innerW:innerWidth,hl:!!document.querySelector('#siteTitle .title-hl'),dhBg:getComputedStyle(document.querySelector('.day-head .dh-date')).backgroundImage.slice(0,30),cardTop:Math.round(document.querySelector('#list .card').getBoundingClientRect().top)})");
    check("P5 390 ar RTL：高亮/日期胶囊正常、无溢出、首卡仍在 P43 工具卡与 P42 横幅之后（<1530）", a.dir === "rtl" && a.hl && a.dhBg.indexOf("gradient") >= 0 && a.docW <= a.innerW + 1 && a.cardTop < 1530, JSON.stringify(a));

// 4) zh 法规页：视觉层不影响 P2 复核/官方门户
await go(390, 844, true, "?lang=zh&tab=info");
const z = await ev("({n:document.querySelectorAll('#infoList .info-card').length,ok:document.querySelectorAll('#infoList .info-badge.ok').length,os:document.querySelectorAll('#officialSources .official-sources-grid a').length,docW:document.documentElement.scrollWidth,innerW:innerWidth,hl:!!document.querySelector('#siteTitle .title-hl')})");
check("P5 中文法规：P54 28 条（含 12 复核 + 16 trusted 自动条目）+ 13 官方门户不变、无溢出、高亮在", z.n >= 28 && z.ok >= 12 && z.os === 13 && z.docW <= z.innerW + 1 && z.hl, JSON.stringify(z));

check("全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
