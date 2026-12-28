// P2 浏览器回归：法规人工复核字段、官方来源清单、22 语种翻译补齐（本地 8765 + Chrome 9222）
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
async function go(w, h, mobile, qs, wait = 500) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Emulation.setTouchEmulationEnabled", { enabled: !!mobile, maxTouchPoints: 5 });
  // 等待本次导航真正提交后再看 __p1Ready，避免 5MB 页面冷加载时读到上一页。
  // 用 performance.timeOrigin 判断换页：syncURL 会重写地址并去掉未知参数，不能用 URL token。
  let t0 = 0; try { t0 = await ev("performance.timeOrigin"); } catch (e) {}
  await send("Page.navigate", { url: BASE + qs + "&_=" + Date.now() });
  for (let i = 0; i < 160; i++) { await sleep(80); try { if (await ev(`performance.timeOrigin !== ${t0} && !!window.__p1Ready`)) break; } catch (e) {} }
  await sleep(wait);
}
await send("Page.bringToFront");
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
await go(390, 844, true, "?lang=zh");
await ev("try{localStorage.clear();}catch(e){}; true");

// ---------- 1) 中文：复核字段 + 官方门户 ----------
await ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(500);
const zh = await ev(`(function(){
  var cards=Array.from(document.querySelectorAll('#infoList .info-card'));
  var oks=cards.filter(function(c){return c.querySelector('.info-badge.ok');});
  var first=oks.filter(function(c){return c.textContent.indexOf('白俄罗斯')>=0;})[0]||oks[0]||cards[0], d=first.querySelector('.info-src'); d.open=true;
  var os=document.getElementById('officialSources'), sum=os.querySelector('summary');
  return {n:cards.length,countLine:document.getElementById('infoCountLine').textContent,
    ok:document.querySelectorAll('#infoList .info-badge.ok').length,
    warn:document.querySelectorAll('#infoList .info-badge.warn').length,
    badges:Array.from(first.querySelectorAll('.info-badge')).map(function(x){return x.textContent.trim();}),
    dt:Array.from(first.querySelectorAll('dt')).map(function(x){return x.textContent.trim();}),
    dd:Array.from(first.querySelectorAll('dd')).map(function(x){return x.textContent.trim();}),
    disc:(first.querySelector('.info-disclaimer')||{}).textContent||'',
    sumH:Math.round(first.querySelector('.info-src summary').getBoundingClientRect().height),
    osExists:!!os,osOpen:os.open,osTitle:os.querySelector('[data-i18n=officialSourcesTitle]').textContent,
    osIntro:os.querySelector('.official-sources-intro').textContent,osCount:os.querySelector('.os-count').textContent,
    osMeta:os.querySelector('.official-sources-meta').textContent,osSumH:Math.round(sum.getBoundingClientRect().height),
    docW:document.documentElement.scrollWidth,innerW:innerWidth};
})()`);
check("P2 中文法规：≥28 条（≥12 复核 + trusted 自动条目；2 条复核 12-24 到期），全部带徽标", zh.n >= 28 && zh.ok >= 12 && zh.warn === zh.n - zh.ok && zh.warn <= 24 && zh.countLine.includes(String(zh.n)), `n=${zh.n}, ok=${zh.ok}, warn=${zh.warn}, count=${zh.countLine}`);
check("P2 复核卡片：Telegram 城市/新闻频道 + 编辑已复核 + 机器翻译；来源/官方声明保留", zh.badges.includes("Telegram 城市/新闻频道") && zh.badges.includes("编辑已复核") && zh.badges.includes("机器翻译，仅供参考") && zh.disc.includes("请以官方发布为准。"), zh.badges.join(" | "));
check("P2 复核字段：适用范围=白俄罗斯、核对日期=2026-12-18；不再显示未提供/未核对", zh.dd.includes("白俄罗斯") && zh.dd.includes("2026-12-18") && !zh.dd.includes("未提供") && !zh.dd.includes("未核对"), zh.dd.slice(0, 7).join(" / "));
check("官方门户折叠块存在、默认收起、摘要 ≥44px、计数 13", zh.osExists && !zh.osOpen && zh.osSumH >= 44 && zh.osCount === "13" && zh.osTitle === "官方来源", `sumH=${zh.osSumH}, title=${zh.osTitle}`);
check("官方门户说明明确“不是官方公告”并指向官方门户；检查日期 2026-12-18", zh.osIntro.includes("不是官方公告") && zh.osMeta.includes("2026-12-18"), zh.osIntro.slice(0, 50));
await ev("document.querySelector('#officialSources > summary').click(); true"); await sleep(300);
const osZh = await ev(`(function(){var os=document.getElementById('officialSources'); var links=Array.from(os.querySelectorAll('.official-sources-grid a')); return {open:os.open,n:links.length,https:links.every(function(a){return a.href.indexOf('https://')===0;}),rel:links.every(function(a){return a.target==='_blank'&&/noopener/.test(a.rel)&&/noreferrer/.test(a.rel);}),minH:Math.min.apply(null,links.map(function(a){return Math.round(a.getBoundingClientRect().height);})),names:links.slice(0,3).map(function(a){return a.querySelector('.os-name').textContent;}),domains:links.map(function(a){return a.querySelector('.os-domain').textContent.replace(/[↗\\s]/g,'');}),docW:document.documentElement.scrollWidth,innerW:innerWidth};})()`);
check("官方门户展开：13 个 HTTPS 链接、全部新标签 noopener noreferrer、触控 ≥44px", osZh.open && osZh.n === 13 && osZh.https && osZh.rel && osZh.minH >= 44, `n=${osZh.n}, minH=${osZh.minH}, rel=${osZh.rel}`);
check("官方门户覆盖 13 个已核对官方域名（旅游/边境/签证/海关/内务/交通/紧急/法律/气象/铁路/公交/央行）", ["belarustourism.by","belarus.travel","gpk.gov.by","mfa.gov.by","customs.gov.by","mvd.gov.by","mintrans.gov.by","mchs.gov.by","pravo.by","belgidromet.by","rw.by","minsktrans.by","nbrb.by"].every(function(d){return osZh.domains.indexOf(d)>=0;}), osZh.domains.join(","));
check("中文信息页 390 无横向溢出", zh.docW <= zh.innerW + 1 && osZh.docW <= osZh.innerW + 1, `doc=${zh.docW}/${zh.innerW}; os=${osZh.docW}/${osZh.innerW}`);

// ---------- 2) 俄语：复核徽标/字段本地化 ----------
await go(390, 844, true, "?lang=ru"); await ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(400);
const ru = await ev(`(function(){var cs=Array.from(document.querySelectorAll('#infoList .info-card')); var oks=cs.filter(function(x){return x.querySelector('.info-badge.ok');}); var c=oks.filter(function(x){return x.textContent.indexOf('Беларусь')>=0;})[0]||oks[0]||cs[0]; var d=c.querySelector('.info-src'); d.open=true; var os=document.getElementById('officialSources'); return {badges:Array.from(c.querySelectorAll('.info-badge')).map(function(x){return x.textContent.trim();}),dd:Array.from(c.querySelectorAll('dd')).map(function(x){return x.textContent.trim();}),title:os.querySelector('[data-i18n=officialSourcesTitle]').textContent,warn:document.querySelectorAll('#infoList .info-badge.warn').length,n:cs.length};})()`);
check("俄语法规：已复核卡片显示 Проверено редакцией / Беларусь / 2026-12-18，无机器翻译徽标；允许 trusted 自动条目未核对", ru.n >= 28 && ru.warn <= 24 && ru.badges.includes("Проверено редакцией") && !ru.badges.some(x => x.includes("Машинный")) && ru.dd.includes("Беларусь") && ru.dd.includes("2026-12-18"), ru.badges.join(" | "));
check("俄语官方门户标题本地化", ru.title === "Официальные порталы", ru.title);

// ---------- 3) 阿拉伯语 RTL ----------
await go(390, 844, true, "?lang=ar"); await ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(400);
await ev("document.querySelector('#officialSources > summary').click(); true"); await sleep(250);
const ar = await ev(`(function(){var cs=Array.from(document.querySelectorAll('#infoList .info-card')); var oks=cs.filter(function(x){return x.querySelector('.info-badge.ok');}); var c=oks.filter(function(x){return x.textContent.indexOf('بيلاروسيا')>=0;})[0]||oks[0]||cs[0]; var d=c.querySelector('.info-src'); d.open=true; var os=document.getElementById('officialSources'); var links=Array.from(os.querySelectorAll('.official-sources-grid a')); return {dir:document.documentElement.dir,badges:Array.from(c.querySelectorAll('.info-badge')).map(function(x){return x.textContent.trim();}),dd:Array.from(c.querySelectorAll('dd')).map(function(x){return x.textContent.trim();}),title:os.querySelector('[data-i18n=officialSourcesTitle]').textContent,n:links.length,minH:Math.min.apply(null,links.map(function(a){return Math.round(a.getBoundingClientRect().height);})),docW:document.documentElement.scrollWidth,innerW:innerWidth};})()`);
check("阿拉伯语 RTL 法规：本地化复核徽标/范围/日期，无横向溢出", ar.dir === "rtl" && ar.n === 13 && ar.docW <= ar.innerW + 1 && ar.dd.includes("بيلاروسيا") && ar.dd.includes("2026-12-18") && ar.badges.some(x => x.includes("مراجعته تحريريًا")), JSON.stringify({dir: ar.dir, docW: ar.docW, innerW: ar.innerW, badges: ar.badges.slice(0, 3)}));
check("阿拉伯语官方门户：标题/13 链接/44px", ar.title === "البوابات الرسمية" && ar.n === 13 && ar.minH >= 44, `n=${ar.n}, minH=${ar.minH}`);

// ---------- 4) 优先语种：每张卡片都有本地化标题（不再出现“原文”缺失徽标） ----------
for (const lg of ["be", "kk", "mn", "uk", "dv"]) {
  await go(390, 844, true, "?lang=" + lg, 350);
  const q = await ev(`(function(){var evd=JSON.parse(document.getElementById('events-data').textContent||'[]'); return {lang:document.documentElement.lang,missing:evd.filter(function(e){return !(e.tl&&e.tl[document.documentElement.lang]);}).length,orig:document.querySelectorAll('#list .tr-badge.orig').length,mt:document.querySelectorAll('#list .tr-badge.mt').length,cards:document.querySelectorAll('#list .card').length,docW:document.documentElement.scrollWidth,innerW:innerWidth};})()`);
  check(`${lg}：全部活动标题翻译覆盖、无“原文”缺失徽标、无溢出`, q.lang === lg && q.missing === 0 && q.orig === 0 && q.cards >= 580 && q.docW <= q.innerW + 1, JSON.stringify(q));
}
await go(390, 844, true, "?lang=kk&tab=info", 350);
const kkInfo = await ev(`(function(){var os=document.getElementById('officialSources'); return {n:document.querySelectorAll('#infoList .info-card').length,checked:document.querySelectorAll('#infoList .info-badge.ok').length,title:os.querySelector('[data-i18n=officialSourcesTitle]').textContent,osLinks:os.querySelectorAll('.official-sources-grid a').length};})()`);
check("哈萨克语信息页：≥28 条（≥12 复核 + trusted 自动条目）、官方门户 13 条", kkInfo.n >= 28 && kkInfo.checked >= 12 && kkInfo.osLinks === 13, JSON.stringify(kkInfo));

check("全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
