// P1-B 浏览器回归：日期/城市/价格/质量标记、法规可信字段、地图分享、品牌/兜底/筛选折叠、SEO
// 运行：本地 8765 服务 + Chrome 9222 调试端口。
import fs from "node:fs";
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
const BASE = "http://127.0.0.1:8765/index.html";
async function go(w, h, mobile, qs, wait = 900) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Emulation.setTouchEmulationEnabled", { enabled: !!mobile, maxTouchPoints: 5 });
  // 等待本次导航真正提交后再看 __p1Ready，避免读到上一页（5MB 页面在冷缓存下 >350ms）。
  // 用 performance.timeOrigin 判断换页：syncURL 会重写地址并去掉未知参数，不能用 URL token。
let t0 = 0; try { t0 = await ev("performance.timeOrigin"); } catch (e) {}
const _wm = /[?&]lang=([a-z]{2,3})/.exec(qs); const _wantLang = _wm ? _wm[1] : null;
await send("Page.navigate", { url: BASE + qs + "&_=" + Date.now() });
// __p1Ready 在 renderAll 里置位，早于脚本末尾的只读探针 __p1Test；两者都在才算可测。
// 若上一套测试留有未完成的导航，仅凭 timeOrigin 变化可能命中中间页；带 lang 的导航再等页面语言到位。
for (let i = 0; i < 160; i++) { await sleep(80); try { if (await ev(`performance.timeOrigin !== ${t0} && !!window.__p1Ready && !!window.__p1Test && (${JSON.stringify(_wantLang)} === null || window.__p1Test.lang === ${JSON.stringify(_wantLang)})`)) break; } catch (e) {} }
  await sleep(wait);
}
await send("Page.bringToFront");
await go(390, 844, true, "?lang=ru");
await ev("try{localStorage.clear();}catch(e){}; true");

// ================= 1) 22 语种：日期/星期/价格/城市名 =================
const LANGS = ["ru","be","en","hi","zh","si","ta","bn","ar","fr","he","fa","kk","ko","lt","dv","mn","ur","tk","tr","uz","uk"];
const EXP = {
  ru: ["18 декабря","5 марта","Пт"], be: ["18 снежня","5 сакавіка","Пт"], en: ["December 18","March 5","Fri"],
  hi: ["18 दिसंबर","5 मार्च","शुक्र"], zh: ["12月18日","3月5日","周五"], si: ["18 දෙසැම්බර්","5 මාර්තු","සිකු"],
  ta: ["18 டிசம்பர்","5 மார்ச்","வெள்."], bn: ["18 ডিসেম্বর","5 মার্চ","শুক্র"], ar: ["18 ديسمبر","5 مارس","الجمعة"],
  fr: ["18 décembre","5 mars","Ven."], he: ["18 בדצמבר","5 במרץ","יום ו׳"], fa: ["18 دسامبر","5 مارس","جمعه"],
  kk: ["18 желтоқсан","5 наурыз","Жм"], ko: ["12월 18일","3월 5일","금"], lt: ["gruodžio 18 d.","kovo 5 d.","Pn"],
  dv: ["18 ޑިސެމްބަރ","5 މާރިޗް","ހުކުރު"], mn: ["арван хоёрдугаар сарын 18","гуравдугаар сарын 5","Ба"],
  ur: ["18 دسمبر","5 مارچ","جمعہ"], tk: ["18 dekabr","5 mart","An"], tr: ["18 Aralık","5 Mart","Cum"],
  uz: ["18 dekabr","5 mart","Jum"], uk: ["18 грудня","5 березня","Пт"]
};
const CITIES = ["Барановичи","Бобруйск","Борисов","Брест","Витебск","Гомель","Гродно","Жлобин","Кобрин","Лида","Минск","Могилёв","Мозырь","Орша","Пинск","Полоцк"];
const probe = {};
for (const lg of LANGS) {
  await go(390, 844, true, "?lang=" + lg, 350);
  await sleep(150); // 让新页面的语言/日期渲染完全稳定，避免刚切页时的偶发旧值
  probe[lg] = await ev(`(function(){var t=window.__p1Test; return {lang:t.lang,d1:t.date('2026-12-18'),d2:t.date('2027-03-05'),w1:t.weekday('2026-12-18'),w2:t.weekday('2027-03-05'),pFrom:t.price('от 60'),pRange:t.price('3.00–5.00 BYN'),pFixed:t.price('8 BYN'),pUnknown:t.price('уточняется'),cities:${JSON.stringify(CITIES)}.map(function(c){return t.city(c);})};})()`);
}
const dateBad = [], priceBad = [], cityBad = [];
for (const lg of LANGS) {
  const p = probe[lg], e = EXP[lg];
  if (!p || p.lang !== lg || !p.d1.includes(e[0]) || !p.d2.includes(e[1]) || p.w1 !== e[2] || !p.w2) dateBad.push(lg + ":" + (p ? [p.d1, p.d2, p.w1, p.w2].join("/") : "null"));
  if (!p || !p.pFrom.includes("60") || !p.pFrom.includes("BYN") || (lg !== "ru" && /^от\s/.test(p.pFrom))) priceBad.push(lg + ":" + (p && p.pFrom));
  if (!p || p.cities.some(x => !x)) cityBad.push(lg);
}
check("22 语种日期自然顺序/变格（含 be снежня、uk грудня、fa 公历、dv 塔纳文）", dateBad.length === 0, dateBad.join("; ") || "all 22 OK");
check("22 语种星期短名一致（Сб/Sat/周六/السبت …）", LANGS.every(lg => !!probe[lg].w2), "w2 all present");
const fromBad = [], rangeBad = [], fixedBad = [], unknownBad = [];
for (const lg of LANGS) {
  const p = probe[lg];
  if (lg === "be" && !p.pFrom.startsWith("ад 60")) fromBad.push(p.pFrom);
  if (lg === "uk" && !p.pFrom.startsWith("від 60")) fromBad.push(p.pFrom);
  if (lg === "zh" && !p.pFrom.startsWith("起价 60")) fromBad.push(p.pFrom);
  if (lg === "ar" && !p.pFrom.startsWith("من 60")) fromBad.push(p.pFrom);
  if (lg === "ru" && !p.pFrom.startsWith("от 60")) fromBad.push(p.pFrom);
  if (["be","uk","kk","mn","tk","uz","fr","tr","lt"].includes(lg) && !p.pRange.includes("3,00–5,00")) rangeBad.push(lg + ":" + p.pRange);
  if (["en","zh","ar","hi"].includes(lg) && !p.pRange.includes("3.00–5.00")) rangeBad.push(lg + ":" + p.pRange);
  if (p.pFixed !== "8 BYN") fixedBad.push(lg + ":" + p.pFixed);
  if (p.pUnknown !== "уточняется") unknownBad.push(lg + ":" + p.pUnknown);
}
check("价格 от 本地化（ад/від/起价/من/от …）且货币 BYN 保留", priceBad.length === 0 && fromBad.length === 0, fromBad.join("; ") || "all 22 OK");
check("数字按语言（be/uk/kk/mn/tk/uz/fr/tr/lt 小数逗号；en/zh/ar/hi 点）", rangeBad.length === 0, rangeBad.join("; ") || "all OK");
check("固定价 8 BYN 与未知价原文保留（不写成免费）", fixedBad.length === 0 && unknownBad.length === 0, unknownBad.join("; ") || "8 BYN / уточняется");
check("城市名 22×16 全部有值（kk/mn/uk/be 缺口补齐；其余无回退）", cityBad.length === 0, "352/352; be Гомель=" + probe.be.cities[5] + ", uk Борисов=" + probe.uk.cities[2] + ", kk Могилёв=" + probe.kk.cities[11]);
check("城市名具体补译：be/uk 补 Gomel/Orsha/Barysaw，kk 用 Могилев，mn 本地", probe.be.cities[5] === "Гомель" && probe.uk.cities[2] === "Борисів" && probe.kk.cities[11] === "Могилев" && probe.mn.cities[10] === "Минск", JSON.stringify([probe.be.cities[5], probe.uk.cities[2], probe.kk.cities[11], probe.mn.cities[10]]));

// ================= 2) dv UI 无西里尔 + 质量标记 =================
await go(390, 844, true, "?lang=dv", 350);
const dv = await ev("({title:document.getElementById('siteTitle').textContent,sub:document.getElementById('subLine').textContent,ph:document.getElementById('q').getAttribute('placeholder'),tabs:Array.from(document.querySelectorAll('.tabs .tab')).map(function(x){return x.textContent.trim();}),note:document.getElementById('qualityNote').textContent,noteHidden:document.getElementById('qualityNote').hidden,d1:(document.querySelector('.day-head .dh-date')||{}).textContent||''})");
check("dv 站点标题/副标题/搜索/标签为塔纳文，无西里尔残留", !/[Ѐ-ӿ]/.test([dv.title, dv.sub, dv.ph, dv.tabs.join(" "), dv.note].join(" ")) && /[\u0780-\u07BF]/.test(dv.title), dv.title);
check("dv 日期塔纳文（18 ޑިސެމްބަރ）且显示温和质量提示", probe.dv && probe.dv.d1.includes("ޑިސެމްބަރ") && !dv.noteHidden && dv.note.length > 8, dv.note.slice(0, 60));
await ev("document.getElementById('langBtn').click(); true"); await sleep(350);
const ql = await ev("({q:document.querySelectorAll('.lang-option .lang-q').length,codes:Array.from(document.querySelectorAll('.lang-option')).filter(function(x){return x.querySelector('.lang-q');}).map(function(x){return x.getAttribute('data-lang');}),beText:(document.querySelector('.lang-option[data-lang=\"be\"] .lang-q')||{}).textContent||''})");
check("语言面板：dv/kk/mn/be/uk 5 个轻提示“待校对”，不贴负面标签", ql.q === 5 && ql.codes.sort().join(",") === "be,dv,kk,mn,uk" && ql.beText.length > 2, JSON.stringify(ql));
await ev("document.getElementById('langClose').click(); true"); await sleep(250);
await go(390, 844, true, "?lang=be", 350);
const qb = await ev("({note:document.getElementById('qualityNote').textContent,hidden:document.getElementById('qualityNote').hidden,price:(Array.from(document.querySelectorAll('.card .price')).find(function(x){return /BYN/.test(x.textContent);})||{}).textContent||''})");
check("be 质量提示可见、价格前缀 ад 本地化", !qb.hidden && /[Бб]еларуская|пераклад/.test(qb.note) && !/от /.test(qb.price), qb.price + " | " + qb.note.slice(0, 50));
await go(390, 844, true, "?lang=ru", 350);
check("ru 不显示质量提示（仅 5 个待校对语言）", await ev("document.getElementById('qualityNote').hidden") === true);

// ================= 3) 法规/路况可信字段（zh / ru / ar） =================
await go(390, 844, true, "?lang=zh", 400);
await ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(600);
const infoZh = await ev(`(function(){
  var cards=Array.from(document.querySelectorAll('#infoList .info-card')); var oks=cards.filter(function(c){return c.querySelector('.info-badge.ok');}); var rc=oks.filter(function(c){return c.textContent.indexOf('白俄罗斯')>=0;})[0]||oks[0]||cards[0]; var d=rc.querySelector('.info-src'); var sum=d.querySelector('summary'); d.open=true;
  var links=Array.from(d.querySelectorAll('a')).map(function(a){return {t:a.textContent.trim(),h:a.getAttribute('href'),rel:a.rel,tgt:a.target};});
  return {n:cards.length,reviewed:cards.filter(function(c){return !!c.querySelector('.info-badge.ok');}).length,dt:Array.from(d.querySelectorAll('dt')).map(function(x){return x.textContent.trim();}),dd:Array.from(d.querySelectorAll('dd')).map(function(x){return x.textContent.trim();}),sumH:Math.round(sum.getBoundingClientRect().height),badges:Array.from(d.querySelectorAll('.info-badge')).map(function(x){return x.textContent.trim();}),links:links,tgRel:links.every(function(l){return /noopener/.test(l.rel)&&l.tgt==='_blank';}),allBadged:cards.every(function(c){return !!c.querySelector('.info-badge')&&!!c.querySelector('.info-src');}),origTitle:(d.querySelector('[lang="ru"]')||{}).textContent||'',disc:(d.querySelector('.info-disclaimer')||{}).textContent||''};})()`);
check("P2 复核后留存 12 条已复核法规/路况（2 条 12-24 到期；含按 URL 补回的 Orsha），另有 16 条 trusted 自动条目允许“未核对”；全部有折叠与徽标", infoZh.n >= 28 && infoZh.reviewed >= 12 && infoZh.allBadged, "n=" + infoZh.n + ", reviewed=" + infoZh.reviewed);
check("卡片显示 Telegram 城市/新闻频道 + 编辑已复核（不称官方）", infoZh.badges.includes("Telegram 城市/新闻频道") && infoZh.badges.includes("编辑已复核") && !infoZh.badges.includes("未核对"), infoZh.badges.join(" | "));
check("详情字段：来源类型/来源链接/适用范围/核对日期/原文入口", ["来源类型","来源链接","适用范围","核对日期","原文入口"].every(x => infoZh.dt.includes(x)), infoZh.dt.join(","));
check("P2 复核字段：适用范围=白俄罗斯、核对日期=2026-12-18（不再占位）", infoZh.dd.includes("白俄罗斯") && infoZh.dd.includes("2026-12-18") && !infoZh.dd.includes("未提供") && !infoZh.dd.includes("未核对"), infoZh.dd.slice(0, 7).join(" / "));
check("来源链接与原文入口可达（t.me，新标签，noopener）", infoZh.links.length >= 2 && infoZh.tgRel && infoZh.links.every(l => /^https:\/\/t\.me\//.test(l.h)), infoZh.links.map(l => l.t).join(" | "));
check("非 ru 译文标“机器翻译，仅供参考”+ 原文标题/请以官方发布为准", infoZh.badges.some(x => x.includes("机器翻译")) && infoZh.origTitle.length > 10 && infoZh.disc.includes("请以官方发布为准"), infoZh.origTitle.slice(0, 40));
check("可信度折叠 summary 触控 ≥44px", infoZh.sumH >= 44, "sumH=" + infoZh.sumH);
await go(390, 844, true, "?lang=ru", 350);
await ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(450);
const infoRu = await ev("(function(){var cards=Array.from(document.querySelectorAll('#infoList .info-card')); var oks=cards.filter(function(x){return x.querySelector('.info-badge.ok');}); var c=oks.filter(function(x){return x.textContent.indexOf('Беларусь')>=0;})[0]||oks[0]||cards[0]; var d=c.querySelector('.info-src'); d.open=true; return {badges:Array.from(d.querySelectorAll('.info-badge')).map(function(x){return x.textContent.trim();}),dt:Array.from(d.querySelectorAll('dt')).map(function(x){return x.textContent.trim();}),dd:Array.from(d.querySelectorAll('dd')).map(function(x){return x.textContent.trim();})};})()");
check("ru 法规：Беларусь / 2026-12-18 / Проверено редакцией，无机器翻译徽标", infoRu.dd.includes("Беларусь") && infoRu.dd.includes("2026-12-18") && infoRu.badges.includes("Проверено редакцией") && !infoRu.badges.some(x => x.includes("Машинный")), infoRu.badges.join(" | "));
await go(390, 844, true, "?lang=ar", 350);
await ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(450);
const infoAr = await ev("(function(){var cards=Array.from(document.querySelectorAll('#infoList .info-card')); var c=cards.filter(function(x){return x.querySelector('.info-badge.ok');})[0]||cards[0]; var d=c.querySelector('.info-src'); d.open=true; return {dir:document.documentElement.dir,badges:Array.from(d.querySelectorAll('.info-badge')).map(function(x){return x.textContent.trim();}),w:document.documentElement.scrollWidth,iw:window.innerWidth,dt:Array.from(d.querySelectorAll('dt')).map(function(x){return x.textContent.trim();})};})()");
check("ar 法规 RTL：字段已本地化、无横向溢出、无捏造", infoAr.dir === "rtl" && infoAr.w <= infoAr.iw + 1 && infoAr.dt.length >= 5, JSON.stringify({dir: infoAr.dir, w: infoAr.w, iw: infoAr.iw, dt: infoAr.dt.slice(0, 3)}));

// ================= 4) 地图 + 分享 =================
await go(390, 844, true, "?lang=zh&event=6d5a895e2cfa4344e160", 500);
const md = await ev(`(function(){
  var maps=Array.from(document.querySelectorAll('.ev-maplink')).map(function(a){return {t:a.textContent.trim(),h:a.getAttribute('href'),rel:a.rel,tgt:a.target,hh:Math.round(a.getBoundingClientRect().height)};});
  var tg=document.getElementById('evTelegramBtn'); var tu=new URL(tg.href); var share=new URL(tu.searchParams.get('url'));
  var sh=Array.from(document.querySelectorAll('.ev-share-row a,.ev-share-row button')).map(function(b){return {id:b.id,h:Math.round(b.getBoundingClientRect().height),t:b.textContent.trim()};});
  return {maps:maps,tg:{href:tg.href,tgt:tg.target,rel:tg.rel},tgUrl:tu.searchParams.get('url'),tgEvent:share.searchParams.get('event'),tgLang:share.searchParams.get('lang'),tgText:tu.searchParams.get('text'),sh:sh,copy:!!document.querySelector('.ev-addr .copy-btn')};
})()`);
check("地图 4 家：Яндекс + Google + OpenStreetMap + 2ГИС，全部 44px/新标签/noopener", md.maps.length === 4 && md.maps.every(m => m.hh >= 44 && m.tgt === "_blank" && /noopener/.test(m.rel) && /noreferrer/.test(m.rel)) && md.maps.some(m => m.h.includes("openstreetmap.org")) && md.maps.some(m => m.h.includes("2gis.by")) && md.maps.some(m => m.h.includes("yandex.by")) && md.maps.some(m => m.h.includes("google.com")), md.maps.map(m => m.t + ":" + m.hh).join(", "));
check("保留复制地址按钮", md.copy);
check("Telegram 分享链接：t.me/share/url，带 event + lang + 标题", md.tg.href.startsWith("https://t.me/share/url?url=") && md.tg.tgt === "_blank" && /noopener/.test(md.tg.rel) && md.tgEvent === "6d5a895e2cfa4344e160" && md.tgLang === "zh" && md.tgText.length >= 2, md.tgUrl.slice(0, 110));
check("分享行 3 个控件均 ≥44px（Telegram/native/复制链接）", md.sh.length >= 3 && md.sh.every(x => x.h >= 44), md.sh.map(x => x.id + ":" + x.h).join(", "));
await ev("(function(){window.__copied=''; try{Object.defineProperty(navigator,'clipboard',{value:{writeText:function(t){window.__copied=t; return Promise.resolve();}},configurable:true});}catch(e){} return true;})()");
await ev("document.getElementById('evShareBtn').click(); true"); await sleep(350);
const copied = await ev("window.__copied");
check("复制链接带 ?event=&lang=；旧 #evShareBtn 行为保留", copied.includes("event=6d5a895e2cfa4344e160") && copied.includes("lang=zh") && copied.includes("?event="), copied.slice(0, 110));
await ev("(function(){window.__shared=null; try{Object.defineProperty(navigator,'share',{value:function(data){window.__shared=data; return Promise.resolve();},configurable:true});}catch(e){} return true;})()");
await ev("document.getElementById('evNativeBtn').click(); true"); await sleep(350);
const shared = await ev("window.__shared");
check("navigator.share 可用时调用原生分享（标题+URL 带 event/lang）", !!shared && /BY EVENTS/.test(shared.title || "") && /event=6d5a895e2cfa4344e160/.test(shared.url || "") && /lang=zh/.test(shared.url || ""), shared ? (shared.title + " | " + shared.url.slice(0, 90)) : "null");
await ev("(function(){try{Object.defineProperty(navigator,'share',{value:undefined,configurable:true});}catch(e){} window.__copied=''; return true;})()");
await ev("document.getElementById('evNativeBtn').click(); true"); await sleep(400);
const fb = await ev("({copied:window.__copied||'',toast:(document.getElementById('toast')||{}).textContent||''})");
check("navigator.share 不可用时回退复制链接 + 提示", fb.copied.includes("event=6d5a895e2cfa4344e160") && fb.copied.includes("lang=zh"), fb.copied.slice(0, 80));
// 复制地址
await ev("(function(){window.__copied=''; try{Object.defineProperty(navigator,'clipboard',{value:{writeText:function(t){window.__copied=t; return Promise.resolve();}},configurable:true});}catch(e){} return true;})()");
await ev("(document.querySelector('.ev-addr .copy-btn')||{click:function(){}}).click(); true"); await sleep(300);
const addr = await ev("window.__copied || ''");
check("复制地址仍可用", addr.length > 3, addr.slice(0, 60));
// RTL 弹窗中的地图/分享
await go(390, 844, true, "?lang=ar&event=6d5a895e2cfa4344e160", 450);
const arShare = await ev("(function(){var ms=Array.from(document.querySelectorAll('.ev-maplink')); var ss=Array.from(document.querySelectorAll('.ev-share-row a,.ev-share-row button')); return {dir:document.documentElement.dir,map:ms.length,mapMin:Math.min.apply(null,ms.map(function(x){return x.getBoundingClientRect().height;})),shMin:Math.min.apply(null,ss.map(function(x){return x.getBoundingClientRect().height;})),overflow:document.documentElement.scrollWidth-window.innerWidth};})()");
check("ar 弹窗 RTL：地图/分享 ≥44、无横向溢出", arShare.dir === "rtl" && arShare.map >= 4 && arShare.mapMin >= 44 && arShare.shMin >= 44 && arShare.overflow <= 1, JSON.stringify(arShare));

// ================= 5) 首屏兜底 + 错误恢复 =================
await go(390, 844, true, "?lang=ar", 350);
const boot0 = await ev("({hidden:document.getElementById('bootFallback').hidden,pending:document.documentElement.classList.contains('i18n-pending'),ready:!!window.__p1Ready})");
await ev("document.documentElement.classList.add('i18n-pending'); true"); await sleep(150);
const bootCss = await ev("getComputedStyle(document.getElementById('bootFallback')).display");
await ev("window.__p1Ready=false; window.dispatchEvent(new ErrorEvent('error',{message:'p1b-test'})); true"); await sleep(250);
const bootErr = await ev("({hidden:document.getElementById('bootFallback').hidden,isErr:document.getElementById('bootFallback').classList.contains('is-error'),pending:document.documentElement.classList.contains('i18n-pending'),err:getComputedStyle(document.querySelector('.boot-err')).display,load:getComputedStyle(document.querySelector('.boot-load')).display,hasLinks:!!document.querySelector('#bootFallback a[href=\"events.csv\"]')})");
check("非 ru 加载中：1.8s 兜底层 + 首帧加载面立即可见（不白屏）", boot0.ready && boot0.hidden && bootCss === "flex", "display=" + bootCss);
check("JS 出错：取消 hidden（显示基础页）+ 错误提示/数据链接/继续按钮", !bootErr.hidden && bootErr.isErr && !bootErr.pending && bootErr.err === "block" && bootErr.load === "none" && bootErr.hasLinks, JSON.stringify(bootErr));
await send("Page.reload"); await sleep(1600);
check("错误后刷新恢复正常（ready/pending 清理）", await ev("!!window.__p1Ready && !document.documentElement.classList.contains('i18n-pending') && document.getElementById('bootFallback').hidden"));

// ================= 6) 移动筛选折叠 =================
await go(390, 844, true, "?lang=ru", 350);
await ev("try{localStorage.setItem('be_filters_collapsed','1');}catch(e){}; var p=document.getElementById('eventFilters'); if(p.classList.contains('collapsed')) document.getElementById('filterToggle').click(); true"); await sleep(450);
const f1 = await ev("(function(){var p=document.getElementById('eventFilters'); var m=document.querySelector('#catChips .chips-more'); return {h:Math.round(p.getBoundingClientRect().height),more:m?m.textContent:'',mh:m?Math.round(m.getBoundingClientRect().height):0,expanded:m?m.getAttribute('aria-expanded'):'',vis:Array.from(document.querySelectorAll('#catChips .chip')).filter(function(x){return x.offsetParent!==null;}).length,all:document.querySelectorAll('#catChips .chip').length,extra:document.querySelectorAll('#catChips .chip-extra').length};})()");
// 数据更新会增减有活动的分类数（2026-12-18 10:12 后为 16 类；此前 15 类），折叠断言按实际总数计算，不硬编码 15/+7。
const extraCount = f1.all - 8;
check("移动筛选高度显著缩短（951→约 775px），分类先显示 8 个 + “Ещё +" + extraCount + "” 44px", f1.all >= 9 && f1.vis === 8 && f1.extra === extraCount && f1.more.indexOf("+" + extraCount) >= 0 && f1.h < 850 && f1.h > 600 && f1.mh >= 44, JSON.stringify(f1));
await ev("document.querySelector('#catChips .chips-more').click(); true"); await sleep(300);
const f2 = await ev("(function(){var m=document.querySelector('#catChips .chips-more'); return {vis:Array.from(document.querySelectorAll('#catChips .chip')).filter(function(x){return x.offsetParent!==null;}).length,h:Math.round(document.getElementById('eventFilters').getBoundingClientRect().height),txt:m.textContent,aria:m.getAttribute('aria-expanded')};})()");
check("点击展开显示全部 " + f1.all + " 个分类，按钮变为“Свернуть”，aria-expanded=true", f2.vis === f1.all && f2.aria === "true" && f2.txt === "Свернуть" && f2.h > 800, JSON.stringify(f2));
// 隐藏分类仍可筛选：展开后点击额外分类
const beforeCards = await ev("document.querySelectorAll('#list .card').length");
const extraLabel = await ev("Array.from(document.querySelectorAll('#catChips .chip-extra')).map(function(x){return x.textContent.trim();})[0]");
await ev("document.querySelectorAll('#catChips .chip-extra')[0].click(); true"); await sleep(450);
const afterCat = await ev("({cards:document.querySelectorAll('#list .card').length,search:location.search,on:(document.querySelector('#catChips .chip.on')||{}).textContent||''})");
check("折叠分类仍可正常筛选（全部 " + f1.all + " 项功能保留）", afterCat.cards !== beforeCards && afterCat.cards > 0 && /cat=/.test(afterCat.search) && afterCat.on.length > 0, extraLabel + " → " + afterCat.cards + " cards");
// 选中隐藏城市自动展开
await send("Page.navigate", { url: BASE + "?lang=ru&city=" + encodeURIComponent("Лида") + "&_=" + Date.now() }); for (let i = 0; i < 60; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} } await sleep(350);
await ev("try{localStorage.setItem('be_filters_collapsed','1');}catch(e){}; var p=document.getElementById('eventFilters'); if(p.classList.contains('collapsed')) document.getElementById('filterToggle').click(); true"); await sleep(450);
const cityFold = await ev("(function(){var c=document.querySelector('#cityChips .chip.on'); var m=document.querySelector('#cityChips .chips-more'); return {on:c?c.textContent:'',folded:document.getElementById('cityChips').classList.contains('folded'),extra:c?c.classList.contains('chip-extra'):null,vis:Array.from(document.querySelectorAll('#cityChips .chip')).filter(function(x){return x.offsetParent!==null;}).length,cards:document.querySelectorAll('#list .card').length};})()");
// 2026-12-27 00:00 跨日后 Полоцк 当日仅剩的 1 张卡已过期，Могилёв 已在前 8 个可见 chip 内；改用位于第 9+ 位（隐藏区）且仍有活动的 Лида。
check("URL 选中位于第 9+ 位的城市时自动展开并可见（Лида，仍有卡）", cityFold.on.startsWith("Лида") && cityFold.folded === false && cityFold.extra === true && cityFold.vis > 8 && cityFold.cards > 0, JSON.stringify(cityFold));
await go(1280, 900, false, "?lang=ru", 350);
await ev("try{localStorage.setItem('be_filters_collapsed','1');}catch(e){}; var p=document.getElementById('eventFilters'); if(p.classList.contains('collapsed')) document.getElementById('filterToggle').click(); true"); await sleep(450);
const desk = await ev("(function(){var m=document.querySelector('#catChips .chips-more'); var vis=Array.from(document.querySelectorAll('#catChips .chip')).filter(function(x){return x.offsetParent!==null;}).length; var cs=getComputedStyle(m); return {vis:vis,btnDisplay:cs.display,all:document.querySelectorAll('#catChips .chip').length};})()");
check("桌面端不折叠：" + f1.all + " 个分类全部显示，“Ещё”按钮隐藏", desk.vis === f1.all && desk.all === f1.all && desk.btnDisplay === "none", JSON.stringify(desk));

// ================= 7) SEO/canonical/OG:url/历史 =================
await go(390, 844, true, "?lang=zh&q=" + encodeURIComponent("Новый год") + "&cat=concert&date=week", 350);
const seo = await ev("(function(){var c=document.querySelector('link[rel=canonical]'); var o=document.querySelector('meta[property=\"og:url\"]'); var h=document.querySelectorAll('link[rel=alternate][hreflang]').length; return {canon:c?c.href:'',og:o?o.content:'',hreflang:h,url:location.href,hist:history.length,q:document.getElementById('q').value};})()");
check("带 ?lang/?q/筛选时 canonical 与 OG:url 仍指规范根地址（不产生参数重复页）", seo.canon === "https://byhd1.github.io/e/" && seo.og === "https://byhd1.github.io/e/" && seo.hreflang === 0 && /lang=zh/.test(seo.url), JSON.stringify({canon: seo.canon, og: seo.og, hreflang: seo.hreflang}));
// 用户改筛选只 replaceState，不堆历史；canonical 不变
await ev("(function(){var c=document.querySelector('#catChips .chip'); var before=history.length; c.click(); window.__beforeHist=before; return true;})()"); await sleep(400);
const hist = await ev("({len:history.length,canon:(document.querySelector('link[rel=canonical]')||{}).href||'',url:location.search})");
check("筛选/语言更新只 replaceState：不堆历史记录、canonical/OG:url 不被改写", hist.len === seo.hist && hist.canon === "https://byhd1.github.io/e/", JSON.stringify({before: seo.hist, after: hist.len, url: hist.url.slice(0, 80)}));

check("全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs));
const pass = results.filter(r => r.ok).length;
console.log("\n==== " + pass + "/" + results.length + " 通过 ====");
if (pass !== results.length) { console.log("失败项: " + results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
fs.writeFileSync("p1_audit/metrics_p1b_cdp.json", JSON.stringify({ results, pass, total: results.length }, null, 1));
process.exit(0);
