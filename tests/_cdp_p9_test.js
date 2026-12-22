// P9 地图 Hero 浏览器回归：v4 白色 3D 打印首府 + 六州刺绣纹样、MINSK 标签牌、动态日期、手机今日徽章、来源说明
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
async function go(w, h, mobile, qs, wait = 600) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Emulation.setTouchEmulationEnabled", { enabled: !!mobile, maxTouchPoints: 5 });
  await send("Network.setCacheDisabled", { cacheDisabled: true });
  await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html" + qs + (qs.includes("?") ? "&" : "?") + "_=" + Date.now() });
  for (let i = 0; i < 160; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(wait);
}
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p9_audit/after/" + n, Buffer.from(r.result.data, "base64")); }
const minskDate = () => ev(`(function(){var d=new Date(Date.now()+3*3600*1000);function p(n){return (n<10?'0':'')+n;}return p(d.getUTCDate())+'.'+p(d.getUTCMonth()+1);})()`);

await send("Page.bringToFront");
const MD = await (async () => { await go(1280, 900, false, "?lang=zh", 500); return await minskDate(); })();

// ---------- A. 1280 桌面：地图可见、结构、MINSK 标签牌、动态日期、来源 ----------
const D = await ev(`(function(){
  var art=document.querySelector('.hero-art'); var svg=art?art.querySelector('svg'):null; var r=art.getBoundingClientRect(); var sr=svg?svg.getBoundingClientRect():null;
  var dt=document.querySelector('.hero-art .map-date'); var credit=document.getElementById('mapCredit'); var a=credit?credit.querySelector('a'):null;
  var tag=Array.from(document.querySelectorAll('.hero-art text')).filter(function(t){return t.textContent==='MINSK';})[0]; var tagRect=tag?tag.getBoundingClientRect():null;
  var dm=document.querySelector('.day-map-mini');
  return {artVis:getComputedStyle(art).display!=='none',aw:Math.round(r.width),ah:Math.round(r.height),sw:Math.round(sr.width),sh:Math.round(sr.height),
    vb:svg?svg.getAttribute('viewBox'):'',ids:['geo-brest','geo-minsk-city','pat-brest','pat-minsk-city','wm-minsk','wm-brest'].every(function(id){return !!document.getElementById(id);}),
    uses:document.querySelectorAll('.hero-art use').length,imgs:document.querySelectorAll('.hero-art img, .hero-art image').length,
    patterns:document.querySelectorAll('.hero-art pattern[id^="pat-"]').length,wb:document.querySelectorAll('.hero-art .wb').length,
    date:dt?dt.textContent:'',tag:tag?tag.textContent:'',tagW:tagRect?Math.round(tagRect.width):0,tagWeight:tag?tag.getAttribute('font-weight'):'',tagFill:tag?tag.getAttribute('fill'):'',
    cream:Array.from(document.querySelectorAll('.hero-art rect')).some(function(x){return (x.getAttribute('fill')||'').toUpperCase()==='#FFF9EE';}),
    dayMini:dm?getComputedStyle(dm).display:'none',cardTop:Math.round(document.querySelector('#list .card').getBoundingClientRect().top),
    heroBottom:Math.round(document.querySelector('.hero').getBoundingClientRect().bottom),docW:document.documentElement.scrollWidth,innerW:innerWidth,
    credit:credit?credit.textContent.replace(/\\s+/g,' ').trim():'',creditHref:a?a.href:'',creditRel:a?a.rel:'',creditTarget:a?a.target:'',
    artAria:art.getAttribute('aria-hidden'),h1:document.querySelector('.hero h1').textContent,lang:document.documentElement.lang};
})()`);
check("P9 1280 桌面：v4 地图 Hero 显示，内联 SVG（约 280px），无位图/外链，装饰 aria-hidden", D.artVis && D.sw >= 270 && D.sw <= 300 && D.vb === "0 0 260 190" && D.imgs === 0 && D.artAria === "true" && D.lang === "zh", JSON.stringify({artVis: D.artVis, sw: D.sw, sh: D.sh, vb: D.vb, imgs: D.imgs, aria: D.artAria}));
check("P9 地图结构：7 州轮廓/7 绣纹 pattern/6 白色模型 use 全在，白色模型细线使用共享 .wb", D.ids && D.patterns === 7 && D.uses >= 20 && D.wb >= 150 && D.artVis, JSON.stringify({ids: D.ids, patterns: D.patterns, uses: D.uses, wb: D.wb}));
check("P9 MINSK 标签牌：奶油底 #FFF9EE + 深靛蓝字 #263352 + 900 粗体（字号按比例约 9.3px）", D.tag === "MINSK" && D.tagWeight === "900" && D.tagFill === "#263352" && D.cream && D.tagW > 24, JSON.stringify({tag: D.tag, w: D.tagW, weight: D.tagWeight, fill: D.tagFill, cream: D.cream}));
check("P9 动态日期（桌面）：日期签 = 明斯克今天 DD.MM，不是写死 18.12", D.date === MD && MD !== "18.12", JSON.stringify({date: D.date, want: MD}));
// P42：今日日期头下新增 87px 的「持续进行的多日活动」横幅（位于首卡之前），首卡随之约下移一个横幅高度
check("P9 桌面隐藏手机徽章、不横溢、首卡仍在首屏（cardTop<980；P35 日期条+P42 多日横幅后）", D.dayMini === "none" && D.docW <= D.innerW + 1 && D.cardTop < 980 && D.heroBottom < 330, JSON.stringify({dayMini: D.dayMini, docW: D.docW, innerW: D.innerW, cardTop: D.cardTop, heroBottom: D.heroBottom}));
check("P9 来源说明可见：非官方/非导航 + geoBoundaries（CC BY 4.0）+ 新标签链接安全", /示意地图/.test(D.credit) && /非官方/.test(D.credit) && /geoBoundaries/.test(D.credit) && /CC BY 4\.0/.test(D.credit) && D.creditHref === "https://www.geoboundaries.org/" && D.creditTarget === "_blank" && /noopener/.test(D.creditRel) && /noreferrer/.test(D.creditRel), JSON.stringify({credit: D.credit.slice(0, 120), href: D.creditHref, rel: D.creditRel}));
await shot("p9_cdp_1280_zh_top.png");
await ev("window.scrollTo(0, document.documentElement.scrollHeight - 900); true"); await sleep(400);
const FOOT = await ev("(function(){var c=document.getElementById('mapCredit');var r=c.getBoundingClientRect();return {top:Math.round(r.top),h:Math.round(r.height),vis:r.top<innerHeight&&r.bottom>0,text:c.textContent.replace(/\\s+/g,' ').trim()};})()");
check("P9 页面底部来源署名实际可见（含 geoBoundaries/CC BY 4.0）", FOOT.vis && FOOT.h > 0 && /geoBoundaries/.test(FOOT.text) && /CC BY 4\.0/.test(FOOT.text), JSON.stringify(FOOT));
await ev("window.scrollTo(0, 0); true"); await sleep(300);

// ---------- B. 390 手机：Hero 地图收成今天日期头侧的 88px 徽章 ----------
await go(390, 844, true, "?lang=zh", 600);
const M = await ev(`(function(){
  var art=document.querySelector('.hero-art'); var mini=document.querySelector('.day-map-mini'); var mm=document.querySelectorAll('.day-map-mini').length;
  var r=mini?mini.getBoundingClientRect():null; var g=mini?mini.closest('.day-group'):null; var hd=mini?mini.closest('.day-head'):null;
  var md=mini?mini.querySelector('.map-date'):null; var heroDate=document.querySelector('.hero-art .map-date');
  var uses=mini?Array.from(mini.querySelectorAll('use')):[]; var ub=uses[0]?uses[0].getBoundingClientRect():null;
  var overlaps=false; if(mini&&hd){ var mr=mini.getBoundingClientRect(); overlaps=Array.from(hd.children).filter(function(c){return c!==mini;}).some(function(c){var q=c.getBoundingClientRect();return !(q.right<=mr.left||q.left>=mr.right||q.bottom<=mr.top||q.top>=mr.bottom);}); }
  var card=document.querySelector('#list .card'); var first=document.querySelector('#list .day-group');
  return {artDisp:art?getComputedStyle(art).display:'none',mini:!!mini,mm:mm,vis:mini?getComputedStyle(mini).display!=='none':false,w:r?Math.round(r.width):0,h:r?Math.round(r.height):0,
    grp:g?g.getAttribute('data-date'):'',today:first?first.getAttribute('data-date'):'',inHead:!!hd,date:md?md.textContent:'',heroDate:heroDate?heroDate.textContent:'',
    uses:uses.length,useW:ub?Math.round(ub.width):0,useH:ub?Math.round(ub.height):0,aria:mini?mini.getAttribute('aria-hidden'):'',overlaps:overlaps,
    cardTop:Math.round(card.getBoundingClientRect().top),docW:document.documentElement.scrollWidth,innerW:innerWidth,headH:hd?Math.round(hd.getBoundingClientRect().height):0};
})()`);
check("P9 390 手机：Hero 大图隐藏，今天日期头里出现唯一 88px 地图徽章（不新增首屏高度；首卡在 P43 工具卡+P42 多日横幅后 <1500）", M.artDisp === "none" && M.mini && M.mm === 1 && M.vis && M.inHead && Math.abs(M.w - 88) <= 2 && Math.abs(M.h - 88) <= 2 && M.cardTop < 1500, JSON.stringify({artDisp: M.artDisp, mm: M.mm, w: M.w, h: M.h, cardTop: M.cardTop, headH: M.headH}));
check("P9 手机徽章：属于“今天”组，含 7 州+白模的 <use>（有实际尺寸），aria-hidden，不压日期/活动数", M.grp === M.today && M.grp.length === 10 && M.inHead && M.uses >= 15 && M.useW > 20 && M.useH > 15 && M.aria === "true" && !M.overlaps, JSON.stringify({grp: M.grp, uses: M.uses, useW: M.useW, useH: M.useH, overlaps: M.overlaps, aria: M.aria, inHead: M.inHead}));
check("P9 手机徽章日期带 · BY，与桌面日期签同源动态（明斯克今天）", M.date === MD + " · BY" && M.heroDate === MD, JSON.stringify({date: M.date, want: MD + " · BY", heroDate: M.heroDate}));
check("P9 390 无横向溢出、首卡仍在 P43 工具卡+P42 横幅之后（cardTop<1500）、首组仍是今天", M.docW <= M.innerW + 1 && M.cardTop < 1500 && M.grp === M.today, JSON.stringify({docW: M.docW, innerW: M.innerW, cardTop: M.cardTop, grp: M.grp}));
await shot("p9_cdp_390_zh_top.png");
await ev("window.scrollTo(0, Math.max(0, document.querySelector('.day-map-mini').getBoundingClientRect().top + scrollY - 150)); true"); await sleep(400);
await shot("p9_cdp_390_zh_daymini.png");

// ---------- C. 重渲染：今天 chip / 搜索过滤后，徽章仍只在今天组、日期仍正确 ----------
await ev("window.scrollTo(0, 0); true"); await sleep(200);
await ev("document.querySelector('.qchip[data-qk=\"today\"]').click(); true"); await sleep(700);
const F = await ev("(function(){var m=document.querySelectorAll('.day-map-mini');return {n:m.length,grp:m[0]?m[0].closest('.day-group').getAttribute('data-date'):'',date:m[0]?m[0].querySelector('.map-date').textContent:'',cards:document.querySelectorAll('#list .card').length};})()");
check("P9 今天筛选重渲染：仍恰好 1 个徽章，位于今天组，日期=今天 · BY", F.n === 1 && F.grp === M.today && F.date === MD + " · BY" && F.cards > 0, JSON.stringify(F));
await ev("document.querySelector('.qchip[data-qk=\"today\"]').click(); true"); await sleep(600);
await ev("(function(){var q=document.getElementById('q');q.value='zzzzznoresult';q.dispatchEvent(new Event('input',{bubbles:true}));return true;})()"); await sleep(700);
const S = await ev("(function(){return {cards:document.querySelectorAll('#list .card').length,mini:document.querySelectorAll('.day-map-mini').length,empty:!document.getElementById('empty').hidden};})()");
check("P9 搜索无结果时不残留地图徽章（列表重渲染干净）", S.cards === 0 && S.mini === 0 && S.empty, JSON.stringify(S));
await ev("(function(){var q=document.getElementById('q');q.value='';q.dispatchEvent(new Event('input',{bubbles:true}));return true;})()"); await sleep(700);
const R = await ev("(function(){var m=document.querySelector('.day-map-mini');return {n:document.querySelectorAll('.day-map-mini').length,grp:m?m.closest('.day-group').getAttribute('data-date'):'',date:m?m.querySelector('.map-date').textContent:'',cards:document.querySelectorAll('#list .card').length};})()");
check("P9 清空搜索后徽章恢复（今天组、日期仍动态）", R.n === 1 && R.grp === M.today && R.date === MD + " · BY" && R.cards > 200, JSON.stringify({n: R.n, grp: R.grp, date: R.date, cards: R.cards}));

// ---------- D. 320 阿拉伯语 RTL：64px 徽章、无溢出、不压字 ----------
await go(320, 640, true, "?lang=ar", 700);
const A = await ev(`(function(){
  var mini=document.querySelector('.day-map-mini'); var r=mini?mini.getBoundingClientRect():null; var hd=mini?mini.closest('.day-head'):null;
  var overlaps=false; if(mini&&hd){ var mr=mini.getBoundingClientRect(); overlaps=Array.from(hd.children).filter(function(c){return c!==mini;}).some(function(c){var q=c.getBoundingClientRect();return !(q.right<=mr.left||q.left>=mr.right||q.bottom<=mr.top||q.top>=mr.bottom);}); }
  var u=mini?mini.querySelector('use'):null; var ur=u?u.getBoundingClientRect():null;
  return {dir:document.documentElement.dir,lang:document.documentElement.lang,n:document.querySelectorAll('.day-map-mini').length,w:r?Math.round(r.width):0,h:r?Math.round(r.height):0,
    overlaps:overlaps,useW:ur?Math.round(ur.width):0,date:mini&&mini.querySelector('.map-date')?mini.querySelector('.map-date').textContent:'',
    docW:document.documentElement.scrollWidth,innerW:innerWidth,cardTop:Math.round(document.querySelector('#list .card').getBoundingClientRect().top),artDisp:getComputedStyle(document.querySelector('.hero-art')).display};
})()`);
check("P9 320 阿拉伯语 RTL：56px 徽章可见、无横向溢出、不压字、日期仍 DD.MM · BY", A.dir === "rtl" && A.lang === "ar" && A.n === 1 && A.w === 56 && A.h === 56 && !A.overlaps && A.useW >= 16 && A.date === MD + " · BY" && A.docW <= A.innerW + 1 && A.artDisp === "none", JSON.stringify(A));
await shot("p9_cdp_320_ar_top.png");
await ev("window.scrollTo(0, Math.max(0, document.querySelector('.day-map-mini').getBoundingClientRect().top + scrollY - 150)); true"); await sleep(350);
await shot("p9_cdp_320_ar_daymini.png");

// ---------- E. 768 平板：大图 Hero 仍在、徽章隐藏、不溢出 ----------
await go(768, 900, false, "?lang=zh", 650);
const T = await ev("(function(){var a=document.querySelector('.hero-art');var s=a.querySelector('svg').getBoundingClientRect();var m=document.querySelector('.day-map-mini');return {art:getComputedStyle(a).display!=='none',sw:Math.round(s.width),mini:getComputedStyle(m).display,docW:document.documentElement.scrollWidth,innerW:innerWidth,cardTop:Math.round(document.querySelector('#list .card').getBoundingClientRect().top)};})()");
check("P9 768 平板：大图 Hero 显示（约 280px）、手机徽章隐藏、不溢出（首卡 <1020；含 P42 多日横幅）", T.art && T.sw >= 260 && T.sw <= 300 && T.mini === "none" && T.docW <= T.innerW + 1 && T.cardTop < 1020, JSON.stringify(T));

check("P9 全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs.slice(0, 4)));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
