// P11 真实地标白模回归：六州首府真实建筑替换（Minsk Gate / Kholm Gate / Farный / Assumption / Town Hall / Palace）
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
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
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p11_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
const WANT = ["Ворота Минска", "Холмские ворота", "Фарный костёл", "Успенский кафедральный собор", "Могилёвская ратуша", "Дворец Румянцевых-Паскевичей"];
const WANT_ZH = ["明斯克之门", "布列斯特要塞·霍尔姆门", "格罗德诺·法尔内教堂", "维捷布斯克·乌斯宾斯基大教堂", "莫吉廖夫·市政厅", "戈梅利·鲁缅采夫—帕斯克维奇宫"];
const MD = await (async () => { await go(1280, 900, false, "?lang=zh"); return await ev("(function(){var d=new Date(Date.now()+3*3600*1000);function p(n){return (n<10?'0':'')+n;}return p(d.getUTCDate())+'.'+p(d.getUTCMonth()+1);})()"); })();

// ---------- 1280 桌面 ----------
const D = await ev(`(function(){
  var art=document.querySelector('.hero-art'), svg=art.querySelector('svg'); var sr=svg.getBoundingClientRect();
  var lm=Array.from(svg.querySelectorAll('[data-landmark]')).map(function(e){return {en:e.getAttribute('data-landmark'),zh:e.getAttribute('data-landmark-zh'),id:e.id};});
  var texts=Array.from(svg.querySelectorAll('text')).map(function(t){var r=t.getBoundingClientRect();return {t:t.textContent.trim(),l:Math.round(r.left),r:Math.round(r.right),tp:Math.round(r.top),b:Math.round(r.bottom)};});
  var cities=texts.filter(function(x){return ['BREST','GRODNO','VITEBSK','MINSK','MOGILEV','GOMEL'].indexOf(x.t)>=0;});
  var labs=cities.filter(function(x){return x.t!=='MINSK';}); var pairOverlap=false; for(var i=0;i<labs.length;i++)for(var j=i+1;j<labs.length;j++){var a=labs[i],b=labs[j];if(!(a.r<=b.l||b.r<=a.l||a.b<=b.tp||b.b<=a.tp))pairOverlap=true;}
  var tag=cities.filter(function(x){return x.t==='MINSK';})[0]||null;
  var tagRect=Array.from(svg.querySelectorAll('rect')).filter(function(r){return (r.getAttribute('fill')||'').toUpperCase()==='#FFF9EE';}).map(function(r){var q=r.getBoundingClientRect();return {l:q.left,r:q.right,tp:q.top,b:q.bottom};})[0]||null;
  var tagVsLabels=false; if(tagRect){labs.forEach(function(a){if(!(a.r<=tagRect.l||tagRect.r<=a.l||a.b<=tagRect.tp||tagRect.b<=a.tp))tagVsLabels=true;});}
  return {artVis:getComputedStyle(art).display!=='none',sw:Math.round(sr.width),sh:Math.round(sr.height),vb:svg.getAttribute('viewBox'),nodes:svg.querySelectorAll('*').length,
    lm:lm, texts:cities, pairOverlap:pairOverlap, tagVsLabels:tagVsLabels, tag:tag, labelsInside: labs.every(function(x){return x.l>=Math.round(sr.left)-2&&x.r<=Math.round(sr.right)+2&&x.tp>=Math.round(sr.top)-2&&x.b<=Math.round(sr.bottom)+2;}),
    wb:svg.querySelectorAll('.wb').length, clock:svg.querySelectorAll('ellipse[fill="#FFFDF8"]').length, domes:svg.querySelectorAll('path[fill="#EFE4CB"]').length, crosses:svg.querySelectorAll('path[stroke="#BCAD8C"]').length,
    imgs:svg.querySelectorAll('image').length, date:(svg.querySelector('.map-date')||{}).textContent||'', dom:document.querySelectorAll('*').length,
    cardTop:Math.round(document.querySelector('#list .card').getBoundingClientRect().top),docW:document.documentElement.scrollWidth,innerW:innerWidth,heroBottom:Math.round(document.querySelector('.hero').getBoundingClientRect().bottom),
    mini:getComputedStyle(document.querySelector('.day-map-mini')).display};
})()`);
check("P11 1280 桌面：Hero 地图显示（约 280px 内联 SVG，无位图），6 个真实地标元数据全在", D.artVis && D.sw >= 270 && D.sw <= 300 && D.vb === "0 0 260 190" && D.imgs === 0 && D.lm.length === 6 && WANT.every(x => D.lm.some(l => l.en === x)) && WANT_ZH.every(x => D.lm.some(l => l.zh === x)), JSON.stringify({sw: D.sw, nodes: D.nodes, lm: D.lm.map(x => x.id)}));
check("P11 白模识别特征仍在：时钟/圆花饰、暖象牙穹顶、穹顶十字、共享 .wb 细线", D.clock >= 5 && D.domes >= 10 && D.crosses >= 6 && D.wb >= 250, JSON.stringify({clock: D.clock, domes: D.domes, crosses: D.crosses, wb: D.wb}));
check("P11 六个城市标签可见、互不重叠、全在画布内，且不被 MINSK 标签牌压住", D.texts.length === 6 && D.texts.every(x => x.r > x.l && x.b > x.tp) && !D.pairOverlap && !D.tagVsLabels && D.labelsInside && D.tag, JSON.stringify({pairOverlap: D.pairOverlap, tagVsLabels: D.tagVsLabels, inside: D.labelsInside, labels: D.texts.map(x => x.t + "@" + x.l + "," + x.tp)}));
check("P11 MINSK 标签牌仍在（奶油底 + 橙星 + 深靛蓝 900 粗体）", !!D.tag && D.tag.t === "MINSK" && D.tag.r - D.tag.l > 24, JSON.stringify(D.tag));
check("P11 日期仍动态为明斯克今天，非写死 18.12；手机徽章桌面隐藏", D.date === MD && MD !== "18.12" && D.mini === "none", JSON.stringify({date: D.date, want: MD, mini: D.mini}));
check("P11 预算：hero SVG 约 800 节点，DOM < 17,000（P52 687 活动），首卡仍在首屏（<980；P35 日期条 + P42 多日横幅约 149px），无横溢", D.nodes >= 780 && D.nodes <= 900 && D.dom < 17000 && D.cardTop < 980 && D.docW <= D.innerW + 1 && D.heroBottom < 330, JSON.stringify({nodes: D.nodes, dom: D.dom, cardTop: D.cardTop, docW: D.docW, innerW: D.innerW, heroBottom: D.heroBottom}));
await shot("p11_1280_zh_top.png");
await ev("window.scrollTo(0, document.documentElement.scrollHeight - 900); true"); await sleep(400);
const F = await ev("(function(){var c=document.getElementById('mapCredit');var r=c.getBoundingClientRect();return {vis:r.top<innerHeight&&r.bottom>0,h:Math.round(r.height),text:c.textContent.replace(/\\s+/g,' ').trim()};})()");
check("P11 来源署名仍可见（geoBoundaries CC BY 4.0）", F.vis && /geoBoundaries/.test(F.text) && /CC BY 4\.0/.test(F.text), JSON.stringify(F));
await ev("window.scrollTo(0, 0); true"); await sleep(250);

// ---------- 390 手机 ----------
await go(390, 844, true, "?lang=zh");
const M = await ev(`(function(){var art=document.querySelector('.hero-art'), mini=document.querySelector('.day-map-mini');var r=mini.getBoundingClientRect();var hd=mini.closest('.day-head');var overlaps=false;if(hd){var mr=mini.getBoundingClientRect();overlaps=Array.from(hd.children).filter(function(c){return c!==mini;}).some(function(c){var q=c.getBoundingClientRect();return !(q.right<=mr.left||q.left>=mr.right||q.bottom<=mr.top||q.top>=mr.bottom);});}
 return {art:getComputedStyle(art).display,n:document.querySelectorAll('.day-map-mini').length,w:Math.round(r.width),uses:mini.querySelectorAll('use').length,date:mini.querySelector('.map-date').textContent,overlaps:overlaps,cardTop:Math.round(document.querySelector('#list .card').getBoundingClientRect().top),docW:document.documentElement.scrollWidth,innerW:innerWidth};})()`);
check("P11 390 手机：大图收起，今天日期头唯一 88px 徽章（20 个 use 复用白模/纹样），不压字、日期=今天 · BY", M.art === "none" && M.n === 1 && M.w === 88 && M.uses === 20 && M.date === MD + " · BY" && !M.overlaps, JSON.stringify(M));
check("P11 390：无横溢、首卡 <1500（含 P43 移动端工具卡与 P42 多日横幅）", M.docW <= M.innerW + 1 && M.cardTop < 1500, JSON.stringify({cardTop: M.cardTop, docW: M.docW, innerW: M.innerW}));
await shot("p11_390_zh_top.png");
await ev("window.scrollTo(0, Math.max(0, document.querySelector('.day-map-mini').getBoundingClientRect().top + scrollY - 150)); true"); await sleep(350); await shot("p11_390_zh_daymini.png");

// ---------- 320 ar ----------
await go(320, 640, true, "?lang=ar");
const A = await ev("(function(){var m=document.querySelector('.day-map-mini');var r=m.getBoundingClientRect();return {dir:document.documentElement.dir,n:document.querySelectorAll('.day-map-mini').length,w:Math.round(r.width),date:m.querySelector('.map-date').textContent,docW:document.documentElement.scrollWidth,innerW:innerWidth,cardTop:Math.round(document.querySelector('#list .card').getBoundingClientRect().top)};})()");
check("P11 320 ar RTL：56px 徽章、无横溢、日期 今天 · BY", A.dir === "rtl" && A.n === 1 && A.w === 56 && A.date === MD + " · BY" && A.docW <= A.innerW + 1, JSON.stringify(A));
await shot("p11_320_ar_top.png");

// ---------- 768 平板 ----------
await go(768, 900, false, "?lang=zh");
const T = await ev("(function(){var a=document.querySelector('.hero-art');var s=a.querySelector('svg').getBoundingClientRect();return {art:getComputedStyle(a).display!=='none',sw:Math.round(s.width),mini:getComputedStyle(document.querySelector('.day-map-mini')).display,docW:document.documentElement.scrollWidth,innerW:innerWidth,cardTop:Math.round(document.querySelector('#list .card').getBoundingClientRect().top)};})()");
check("P11 768 平板：大图 281px、徽章隐藏、无横溢", T.art && T.sw >= 260 && T.sw <= 300 && T.mini === "none" && T.docW <= T.innerW + 1, JSON.stringify(T));

check("P11 全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs.slice(0, 4)));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
