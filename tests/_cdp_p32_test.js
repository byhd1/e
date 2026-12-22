// P32 · 公共站自动深色模式 CDP 测试：跟随系统、浅色不变、多状态/移动/RTL、可读性与无亮块
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const BASE = "http://127.0.0.1:8765/index.html";
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 200)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception || r.result.exceptionDetails)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable");
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
async function viewport(w, h, mobile) { await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile }); await send("Emulation.setTouchEmulationEnabled", { enabled: !!mobile, maxTouchPoints: mobile ? 5 : 1 }); await sleep(200); }
async function media(theme) { await send("Emulation.setEmulatedMedia", { media: "", features: [{ name: "prefers-color-scheme", value: theme }] }); await sleep(450); }
async function waitReady(lang) {
  for (let i = 0; i < 120; i++) {
    const ok = await ev("(function(){return !!window.__p1Ready && document.querySelectorAll('#list .card').length>0;})()").catch(() => false);
    if (ok && (!lang || (await ev("document.documentElement.lang")).toLowerCase().startsWith(lang))) return true;
    await sleep(150);
  }
  return false;
}
async function nav(lang, tag) {
  await send("Page.navigate", { url: BASE + "?lang=" + lang + "&nostats=1&p32=" + (tag || Date.now()) });
  await sleep(1000);
  const ok = await waitReady(lang); await sleep(450);
  return ok;
}
// Reusable in-page audit: bright surfaces (area>300, luminance>.32), low-contrast text (<4.5), bright borders (>0.36)
const AUDIT = `function(rootSel){
  var root = rootSel ? document.querySelector(rootSel) : document.body;
  function rgb(s){var m=String(s).match(/rgba?\\(([^)]+)\\)/); if(!m) return null; var p=m[1].split(',').map(parseFloat); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1};}
  function lum(c){var f=function(v){v/=255;return v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c.r)+.7152*f(c.g)+.0722*f(c.b);}
  function vis(e){var cs=getComputedStyle(e),r=e.getBoundingClientRect(); if(cs.display==='none'||cs.visibility==='hidden'||parseFloat(cs.opacity)===0)return false; if(r.width<2||r.height<2)return false; return true;}
  var lights=[], texts=[], borders=[];
  root.querySelectorAll('*').forEach(function(e){
    if(!vis(e))return;
    // P42: 醒目的琥珀多日横幅 summary 是有意的高饱和点缀（浅/深色对比度由 _cdp_p42_test.js 单独校验）
    if(e.closest && e.closest('.day-ended.day-multi > summary'))return;
    var tag=e.tagName.toLowerCase(); if(['script','style','svg','path','circle','rect','line','defs','g','img','picture','source'].indexOf(tag)>=0)return;
    var cs=getComputedStyle(e), r=e.getBoundingClientRect(), bg=rgb(cs.backgroundColor);
    if(bg && bg.a>0.08 && lum(bg)>0.32 && r.width*r.height>300) lights.push({tag:tag,id:e.id,cls:String(e.className).slice(0,40),bg:cs.backgroundColor,w:Math.round(r.width),h:Math.round(r.height)});
    ['Top','Right','Bottom','Left'].forEach(function(side){var w=parseFloat(cs['border'+side+'Width']); var col=rgb(cs['border'+side+'Color']); if(w>0&&col&&col.a>.4&&lum(col)>.36) borders.push({tag:tag,cls:String(e.className).slice(0,40),col:cs['border'+side+'Color']});});
    var direct=''; for(var n=0;n<e.childNodes.length;n++){if(e.childNodes[n].nodeType===3) direct+=e.childNodes[n].textContent.trim();}
    if(direct.length>1 && direct.length<140 && tag!=='option'){
      var col=rgb(cs.color), p=e, eff=null; while(p){var b=rgb(getComputedStyle(p).backgroundColor); if(b&&b.a>0.85){eff=b;break;} p=p.parentElement;}
      if(col&&eff){var L1=lum(col),L2=lum(eff);var cr=(Math.max(L1,L2)+.05)/(Math.min(L1,L2)+.05); if(cr<4.5) texts.push({tag:tag,id:e.id,cls:String(e.className).slice(0,40),text:direct.slice(0,30),color:cs.color,bg:'rgb('+eff.r+','+eff.g+','+eff.b+')',cr:Math.round(cr*100)/100});}
    }
  });
  return {lights:lights.slice(0,4), lightN:lights.length, texts:texts.slice(0,4), textN:texts.length, borders:borders.slice(0,4), borderN:borders.length};
}`;
const audit = (sel) => ev("(" + AUDIT + ")(" + JSON.stringify(sel || "") + ")");
const pageState = () => ev(`(function(){
  var h=document.documentElement, b=getComputedStyle(document.body), hero=document.querySelector('.hero'), card=document.querySelector('#list .card');
    var cs=getComputedStyle(h), q=document.querySelector('.qchip:not(.on):not([data-qk="ny"])'), ft=document.getElementById('filterToggle'), ta=Array.from(document.querySelectorAll('.trip-add')).filter(function(b){return b.offsetParent!==null && !b.closest('details.day-multi');})[0];
  var metas=Array.from(document.querySelectorAll('meta[name="theme-color"]')).map(function(m){return [m.content,m.getAttribute('media')||''];});
  return {lang:h.lang,dir:h.dir,iw:innerWidth,docW:h.scrollWidth,mediaDark:matchMedia('(prefers-color-scheme: dark)').matches,colorScheme:cs.colorScheme,
    bg:b.backgroundColor,color:b.color,heroBg:hero?getComputedStyle(hero).backgroundImage.slice(0,160):'',cardBg:card?getComputedStyle(card).backgroundImage.slice(0,120):'',
    cardTitle:card?getComputedStyle(card.querySelector('.card-title')).color:'',
    sub:(document.querySelector('.hero .sub')||{}).innerText?getComputedStyle(document.querySelector('.hero .sub')).color:'',
    statB:(document.querySelector('.hero-stats .stat b')||{}).textContent?getComputedStyle(document.querySelector('.hero-stats .stat b')).color:'',
    chipBorder:q?getComputedStyle(q).borderColor:'', filterBorder:ft?getComputedStyle(ft).borderColor:'', tripAddBorder:ta?getComputedStyle(ta).borderColor:'',
    heroArtFilter:document.querySelector('.hero-art svg')?getComputedStyle(document.querySelector('.hero-art svg')).filter:'',
    miniFilter:document.querySelector('.day-map-mini svg')?getComputedStyle(document.querySelector('.day-map-mini svg')).filter:'',
    metas:metas, cards:document.querySelectorAll('#list .card').length, title:(document.getElementById('siteTitle')||{}).innerText||'',
    langs:(window.__p1Test&&window.__p1Test.langs||[]).length, mark:(window.__p32Doc||null)};
})()`);
const L = (c) => c.replace(/\s+/g, "");

await viewport(1280, 1000, false); await media("light");
let ready = await nav("zh", "light");
const mark = await ev("window.__p32Doc = 'p32-' + Math.random()");
let light = await pageState();
check("P32 浅色基线：媒体查询为 light、背景 #FBFAF7、正文 #202931、76 语种、列表加载", ready && !light.mediaDark && light.bg === "rgb(251, 250, 247)" && light.color === "rgb(32, 41, 49)" && light.colorScheme === "normal" && light.langs === 76 && light.cards > 500, JSON.stringify({ ready, bg: light.bg, color: light.color, scheme: light.colorScheme, cards: light.cards }));
check("P32 浅色：两个 theme-color（亮 #FBFAF7 / 暗 media）与 color-scheme meta 就位", light.metas.length === 2 && light.metas[0][0] === "#FBFAF7" && light.metas[0][1] === "" && light.metas[1][0] === "#0F141C" && /prefers-color-scheme:\s*dark/.test(light.metas[1][1]), JSON.stringify(light.metas));
check("P32 浅色：地图插画不应用深色亮度滤镜（保持原始）", light.heroArtFilter === "none" || !/brightness/.test(light.heroArtFilter), light.heroArtFilter);
await shot("p32_light_zh_1280.png");

// 1) live switch light -> dark, no reload
await media("dark");
await sleep(900); // 等颜色过渡/整页样式重算稳定后再审计
let dark = await pageState();
check("P32 不刷新页面即可随系统切到深色（同一文档标记仍在）", dark.mediaDark && dark.mark === mark && dark.mark !== null, "mark=" + dark.mark);
check("P32 深色：背景 #0F141C / 正文 #F1F4F8 / color-scheme dark / 内容与卡片不变", dark.bg === "rgb(15, 20, 28)" && dark.color === "rgb(241, 244, 248)" && dark.colorScheme === "dark" && /gradient/.test(L(dark.heroBg)) && dark.cards === light.cards && dark.title === light.title, JSON.stringify({ bg: dark.bg, color: dark.color, scheme: dark.colorScheme, cards: dark.cards }));
check("P32 深色：卡片/标题/副标题/统计数字换成夜蓝+暖白+亮蓝", /gradient/.test(L(dark.cardBg)) && dark.cardTitle === "rgb(241, 244, 248)" && dark.sub === "rgb(199, 208, 221)" && dark.statB === "rgb(184, 198, 255)", JSON.stringify({ card: dark.cardBg, title: dark.cardTitle, sub: dark.sub, stat: dark.statB }));
check("P32 深色：修复固定浅色描边（快捷芯片/筛选/行程按钮不再刺眼）", dark.chipBorder === "rgb(59, 71, 91)" && dark.filterBorder === "rgb(59, 71, 91)" && dark.tripAddBorder === "rgb(59, 71, 91)", JSON.stringify({ chip: dark.chipBorder, filter: dark.filterBorder, tripAdd: dark.tripAddBorder }));
check("P32 深色：首页地图与底部小地图已压暗（brightness .68/.72）", /brightness\(0\.68\)/.test(dark.heroArtFilter) && /brightness\(0\.72\)/.test(dark.miniFilter), dark.heroArtFilter + " | " + dark.miniFilter);
// 注意：页面用 content-visibility:auto 跳过屏外日期组。原地切主题时，未渲染的屏外组
// 在滚入视口时才会重算成深色（会被 Chrome 在 getComputedStyle 里暂报旧浅色，见报告）。
// 因此这里只验收首屏可见状态；整页“无亮块/无低对比/无亮边”的审计放在第 8 步
// ——以 prefers-color-scheme:dark 首次加载整页时做（此时所有组都按深色计算）。
await shot("p32_dark_zh_1280.png");

// 2) modal
await ev("document.querySelector('#list .card .card-title').click(); true"); await sleep(650);
let modal = await ev(`(function(){var m=document.getElementById('evModal')||document.querySelector('.ev-modal'), c=getComputedStyle(m), t=document.getElementById('evTitle'), o=document.getElementById('evOverlay');return {open:!o.hidden,bg:c.backgroundColor,color:c.color,title:t?getComputedStyle(t).color:'',closeBg:getComputedStyle(document.getElementById('evClose')).backgroundColor,metaBg:getComputedStyle(document.querySelector('.ev-meta')).backgroundImage.slice(0,80)};})()`);
let a = await audit("#evOverlay");
check("P32 深色活动弹窗：深色面板/浅色标题、无亮块、无低对比文字", modal.open && modal.bg === "rgb(22, 28, 39)" && modal.title === "rgb(241, 244, 248)" && a.lightN === 0 && a.textN === 0 && a.borderN === 0, JSON.stringify(modal) + " " + JSON.stringify({ l: a.lightN, t: a.textN, b: a.borderN }));
await shot("p32_dark_modal_1280.png");
await ev("document.getElementById('evClose').click(); true"); await sleep(350);

// 3) language panel
await ev("document.getElementById('langBtn').click(); true"); await sleep(450);
let lang = await ev(`(function(){var d=document.querySelector('.lang-dialog'), sel=document.querySelector('.lang-option[data-lang="zh"]'), code=sel?sel.querySelector('.code'):null;function rgb(s){var m=s.match(/rgba?\\(([^)]+)\\)/);return m?m[1].split(',').map(parseFloat):[0,0,0,1]}function lum(v){var r=v[0]/255,g=v[1]/255,b=v[2]/255;function f(x){return x<=.04045?x/12.92:Math.pow((x+.055)/1.055,2.4)}return .2126*f(r)+.7152*f(g)+.0722*f(b)}var fg=rgb(getComputedStyle(code).color),bg=rgb(getComputedStyle(sel).backgroundColor),cr=(Math.max(lum(fg),lum(bg))+.05)/(Math.min(lum(fg),lum(bg))+.05);return {open:!document.getElementById('langPanel').hidden,dialogBg:d?getComputedStyle(d).backgroundColor:'',selBg:getComputedStyle(sel).backgroundColor,codeColor:getComputedStyle(code).color,codeContrast:Math.round(cr*100)/100};})()`);
a = await audit(".lang-dialog");
check("P32 深色语言面板：深底、选中项蓝底可读、语言代码对比度 >=4.5、无亮块/低对比", lang.open && lang.selBg === "rgb(30, 42, 71)" && lang.codeContrast >= 4.5 && a.lightN === 0 && a.textN === 0, JSON.stringify(lang) + " " + JSON.stringify({ l: a.lightN, t: a.textN }));
await shot("p32_dark_lang_1280.png");
await ev("document.getElementById('langClose').click(); true"); await sleep(300);

// 4) trip tab (empty state) + info tab
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(550);
let trip = await ev("(function(){var p=document.querySelector('.trip-picker'),e=document.querySelector('.trip-empty');return {bg:getComputedStyle(document.body).backgroundColor,pick:p?getComputedStyle(p).backgroundImage.slice(0,80):'',empty:e?getComputedStyle(e).backgroundColor:'',docW:document.documentElement.scrollWidth,iw:innerWidth};})()");
a = await audit();
check("P32 深色「我的行程」空态：深色容器/无亮块/无低对比文字", /gradient/.test(L(trip.pick)) && a.lightN === 0 && a.textN === 0 && a.borderN === 0, JSON.stringify(trip) + " " + JSON.stringify({ l: a.lightN, t: a.textN, b: a.borderN }));
await shot("p32_dark_trip_1280.png");
await ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(500);
a = await audit();
check("P32 深色「法律法规」列表：信息卡深底、无亮块/低对比", a.lightN === 0 && a.textN === 0 && a.borderN === 0, JSON.stringify({ l: a.lightN, t: a.textN, b: a.borderN }));
await shot("p32_dark_info_1280.png");
await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(450);

// 5) filter + empty search
await ev("document.getElementById('filterToggle').click(); true"); await sleep(400);
a = await audit();
check("P32 深色筛选展开：筛选芯片/日期输入/按钮无亮块或低对比", a.lightN === 0 && a.textN === 0 && a.borderN === 0, JSON.stringify({ l: a.lightN, t: a.textN, b: a.borderN }));
await shot("p32_dark_filter_1280.png");
await ev("document.getElementById('filterToggle').click(); true"); await sleep(250);
await ev("(function(){var q=document.getElementById('q');q.value='zzzznotfound';q.dispatchEvent(new Event('input',{bubbles:true}));return true;})()"); await sleep(900);
a = await audit();
let empty = await ev("({shown:!document.getElementById('empty').hidden,text:document.getElementById('emptyTitle').innerText})");
check("P32 深色搜索空态：空态插画/按钮变暗且文字清晰", empty.shown && a.lightN === 0 && a.textN === 0 && a.borderN === 0, JSON.stringify(empty) + " " + JSON.stringify({ l: a.lightN, t: a.textN, b: a.borderN }));
await shot("p32_dark_empty_1280.png");
await ev("(function(){var q=document.getElementById('q');q.value='';q.dispatchEvent(new Event('input',{bubbles:true}));return true;})()"); await sleep(500);

// 6) mobile 390 dark
await viewport(390, 844, true); await sleep(650);
let mob = await pageState();
  mob.audit = await audit();
check("P32 深色 390 手机：无横向溢出、背景深色、内容随当前数据（P38 重建）", mob.bg === "rgb(15, 20, 28)" && mob.iw === 390 && mob.docW <= 391 && mob.cards === dark.cards, JSON.stringify({ bg: mob.bg, iw: mob.iw, docW: mob.docW, cards: mob.cards }));
check("P32 深色 390：快捷芯片/筛选描边为暗线色；小地图压暗至 .72", mob.chipBorder === "rgb(59, 71, 91)" && mob.filterBorder === "rgb(59, 71, 91)" && /brightness\(0\.72\)/.test(mob.miniFilter), JSON.stringify({ chip: mob.chipBorder, filter: mob.filterBorder, mini: mob.miniFilter }));
check("P32 深色 390 首页：无亮块/无低对比文字/无亮边", mob.audit.lightN === 0 && mob.audit.textN === 0 && mob.audit.borderN === 0, JSON.stringify({ l: mob.audit.lightN, t: mob.audit.textN, b: mob.audit.borderN }));
await shot("p32_dark_zh_390.png");

// mobile modal + language
await ev("document.querySelector('#list .card .card-title').click(); true"); await sleep(650);
let mmodal = await ev("(function(){var m=document.getElementById('evModal')||document.querySelector('.ev-modal');return {bg:getComputedStyle(m).backgroundColor,iw:innerWidth,docW:document.documentElement.scrollWidth};})()");
check("P32 深色 390 活动弹窗：深色面板、无横向溢出", mmodal.bg === "rgb(22, 28, 39)" && mmodal.docW <= 391, JSON.stringify(mmodal));
await shot("p32_dark_modal_390.png");
await ev("document.getElementById('evClose').click(); true"); await sleep(350);
await ev("document.getElementById('langBtn').click(); true"); await sleep(450);
let mlang = await ev("(function(){var d=document.querySelector('.lang-dialog');return {bg:getComputedStyle(d).backgroundColor,iw:innerWidth,docW:document.documentElement.scrollWidth};})()");
check("P32 深色 390 语言面板：深色、无横向溢出", mlang.bg === "rgb(22, 28, 39)" && mlang.docW <= 391, JSON.stringify(mlang));
await shot("p32_dark_lang_390.png");
await ev("document.getElementById('langClose').click(); true"); await sleep(300);

// 7) RTL (ar) dark on mobile
ready = await nav("ar", "ar390"); await sleep(500);
let ar = await ev("(function(){var h=document.documentElement,b=getComputedStyle(document.body);return {lang:h.lang,dir:h.dir,bg:b.backgroundColor,iw:innerWidth,docW:h.scrollWidth,cards:document.querySelectorAll('#list .card').length};})()");
check("P32 深色 390 阿拉伯语 RTL：dir=rtl、背景深色、无横向溢出、卡片正常", ready && ar.lang === "ar" && ar.dir === "rtl" && ar.bg === "rgb(15, 20, 28)" && ar.iw === 390 && ar.docW <= 391 && ar.cards === dark.cards, JSON.stringify(ar));
await shot("p32_dark_ar_390.png");

// 8) dark on fresh load (ru, desktop) + meta / content
await viewport(1280, 1000, false); await media("dark");
ready = await nav("ru", "ru1280"); await sleep(650); let ru = await pageState();
check("P32 深色首次加载（俄语 1280）：媒体 dark、背景深色、标题为俄语、76 语种", ready && ru.lang === "ru" && ru.mediaDark && ru.bg === "rgb(15, 20, 28)" && /Календарь/.test(ru.title) && ru.langs === 76, JSON.stringify({ lang: ru.lang, bg: ru.bg, title: ru.title }));
let freshAudit = await audit();
check("P32 深色首次加载整页：无亮块/无低对比文字/无亮边", freshAudit.lightN === 0 && freshAudit.textN === 0 && freshAudit.borderN === 0, JSON.stringify(freshAudit));
await shot("p32_dark_ru_1280.png");

// 9) back to light: original palette returns (no sticky inline override)
await media("light");
let back = await pageState();
check("P32 切回系统浅色：页面恢复 #FBFAF7 且媒体=false", !back.mediaDark && back.bg === "rgb(251, 250, 247)" && back.color === "rgb(32, 41, 49)", JSON.stringify({ bg: back.bg, m: back.mediaDark }));
await shot("p32_light_ru_1280.png");

check("P32 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`);
// restore emulation for later suites
await send("Emulation.setEmulatedMedia", { media: "", features: [] });
await viewport(1280, 1000, false);
ws.close(); if (passed !== results.length) process.exit(1); process.exit(0);
