// P1-A 浏览器回归：?lang/?q 保留、语言面板与自动识别、原文/译文/机翻、跳过链接/离线/无障碍关键项
// 运行：先本地 8765 服务 + Chrome 9222 调试端口；与旧 _cdp_* 测试一致。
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
async function go(w, h, mobile, qs, wait = 250) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Emulation.setTouchEmulationEnabled", { enabled: !!mobile, maxTouchPoints: 5 });
  // 5.4MB 大页 + 76 语种懒加载在连续回归时冷加载可能超过 2.3s；等新文档真正 ready 再读，
  // 避免读到上一套测试留下的旧页面（用 timeOrigin 判断换页；syncURL 会去掉未知参数，不能用 URL token）。
  let t0 = 0; try { t0 = await ev("performance.timeOrigin"); } catch (e) {}
  await send("Page.navigate", { url: BASE + qs + "&_=" + Date.now() });
  for (let i = 0; i < 250; i++) {
    await sleep(80);
    try {
      if (await ev(`performance.timeOrigin !== ${t0} && document.readyState === "complete" && !!window.__p1Ready && !!window.__p1Test && !document.documentElement.classList.contains("i18n-pending")`)) break;
    } catch (e) {}
  }
  await sleep(wait);
}
await send("Page.bringToFront");
await go(390, 844, true, "?lang=ru");
await ev("try{localStorage.clear();}catch(e){}; true");

// 1) ?lang/?q/filter 保留 + 刷新
// P52 起组合从当前数据动态取（旧写死 Новый год+concert+week 会随日期滚空）
const todayIso = new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Minsk" });
const d7 = new Date(Date.now() + 6 * 864e5).toLocaleDateString("sv-SE", { timeZone: "Europe/Minsk" });
const p1data = JSON.parse(fs.readFileSync("site/data.json", "utf8"));
const p1ev = p1data.find(e => (e.sd || e.d) <= d7 && (e.e || e.d) >= todayIso);
const Q1 = p1ev ? p1ev.t.replace(/[«»"“”]/g, " ").trim().split(/\s+/).slice(0, 2).join(" ") : "Новый год";
const C1 = p1ev ? p1ev.cat : "concert";
await go(390, 844, true, "?lang=zh&q=" + encodeURIComponent(Q1) + "&cat=" + encodeURIComponent(C1) + "&date=week");
const u1 = await ev("({search:location.search,lang:document.documentElement.lang,q:document.getElementById('q').value,cards:document.querySelectorAll('#list .card').length,title:document.getElementById('siteTitle').textContent})");
    check("?lang/?q/筛选首屏生效", u1.lang === "zh" && u1.q === Q1 && u1.cards >= 1 && u1.title.includes("白俄罗斯"), JSON.stringify({ ...u1, Q1, C1 }));
check("首屏后 URL 仍保留 lang 与 q/筛选", /lang=zh/.test(u1.search) && /q=/.test(u1.search) && u1.search.includes("cat=" + encodeURIComponent(C1)) && /date=week/.test(u1.search), u1.search);
await send("Page.reload"); await sleep(2300);
const u2 = await ev("({search:location.search,lang:document.documentElement.lang,q:document.getElementById('q').value,cards:document.querySelectorAll('#list .card').length})");
    check("刷新后语言/搜索/筛选保持", u2.lang === "zh" && u2.q === Q1 && u2.cards >= 1, JSON.stringify(u2));

// 2) 语言面板：76 个母语名称、搜索、键盘、焦点归还、记忆、上下文保留（P28）
await ev("document.getElementById('langBtn').click(); true"); await sleep(350);
const lp = await ev("({hidden:document.getElementById('langPanel').hidden,count:document.querySelectorAll('.lang-option').length,focus:document.activeElement.id,aria:document.getElementById('langBtn').getAttribute('aria-label'),searchAria:document.getElementById('langSearch').getAttribute('aria-label'),flags:Array.from(document.querySelectorAll('.lang-option')).some(function(x){return /[\\u{1F1E6}-\\u{1F1FF}]{2}/u.test(x.textContent);})})");
check("语言面板可搜索/母语名称/无国旗/76 种", !lp.hidden && lp.count === 76 && lp.focus === "langSearch" && lp.searchAria === "查找语言…" && !lp.flags, JSON.stringify(lp));
check("语言按钮 aria-label 本地化", lp.aria === "界面语言: 中文", lp.aria);
await ev("(function(){var s=document.getElementById('langSearch'); s.value='中文'; s.dispatchEvent(new Event('input',{bubbles:true})); return true;})()"); await sleep(200);
const filt = await ev("Array.from(document.querySelectorAll('.lang-option')).map(function(x){return x.getAttribute('data-lang');})");
check("语言搜索过滤（中文）", filt.length === 1 && filt[0] === "zh", JSON.stringify(filt));
await ev("document.querySelector('.lang-option').click(); true"); await sleep(350);
const esc1 = await ev("({hidden:document.getElementById('langPanel').hidden, focus:document.activeElement.id})");
check("选择当前语言后面板关闭且焦点回语言按钮", esc1.hidden && esc1.focus === "langBtn", JSON.stringify(esc1));
// 切英文并保留搜索/筛选/URL
await ev("document.getElementById('langBtn').click(); true"); await sleep(300);
await ev("(function(){var s=document.getElementById('langSearch'); s.value='English'; s.dispatchEvent(new Event('input',{bubbles:true})); return true;})()"); await sleep(150);
await ev("document.querySelector('.lang-option').click(); true"); await sleep(900);
const sw = await ev("({lang:document.documentElement.lang,search:location.search,q:document.getElementById('q').value,cards:document.querySelectorAll('#list .card').length,saved:localStorage.getItem('be_lang_v2'),focus:document.activeElement.id})");
    check("切换语言保留搜索/筛选并记忆", sw.lang === "en" && sw.q === Q1 && sw.cards >= 1 && /lang=en/.test(sw.search) && sw.saved === "en" && sw.focus === "langBtn", JSON.stringify(sw));

// 3) 原文/译文 + 机翻（zh）+ 缺失（mn）
await go(390, 844, true, "?lang=zh&event=6d5a895e2cfa4344e160");
const tr = await ev("({open:!document.getElementById('evOverlay').hidden,title:document.getElementById('evTitle').textContent,toggle:document.querySelectorAll('[data-tr-mode]').length,note:(document.querySelector('.ev-tr-note')||{}).textContent||'',missing:!!document.querySelector('.ev-transbar.missing'),placeNote:(document.querySelector('.ev-place-note')||{}).textContent||''})");
check("演示弹窗打开并显示译文+机翻标注", tr.open && tr.toggle === 2 && tr.title !== "Вий" && /机器翻译/.test(tr.note) && !tr.missing && tr.placeNote.length > 4, JSON.stringify(tr));
await ev("document.querySelector('[data-tr-mode=\"orig\"]').click(); true"); await sleep(350);
const torig = await ev("({title:document.getElementById('evTitle').textContent,note:(document.querySelector('.ev-tr-note')||{}).textContent||'',pressed:Array.from(document.querySelectorAll('[data-tr-mode]')).map(function(x){return x.getAttribute('aria-pressed');})})");
check("原文/译文切换生效且标注俄语原文", torig.title === "Вий" && torig.note.includes("俄语原文") && torig.pressed.join(",") === "false,true", JSON.stringify(torig));
// 切换语言保留弹窗与深链
await ev("document.getElementById('langBtn').click(); true"); await sleep(300);
await ev("(function(){var s=document.getElementById('langSearch'); s.value='English'; s.dispatchEvent(new Event('input',{bubbles:true})); return true;})()"); await sleep(120);
await ev("document.querySelector('.lang-option').click(); true"); await sleep(900);
const tsw = await ev("({open:!document.getElementById('evOverlay').hidden,lang:document.documentElement.lang,title:document.getElementById('evTitle').textContent,search:location.search})");
check("弹窗打开时切语言保留当前活动", tsw.open && tsw.lang === "en" && tsw.title === "Viy" && /event=6d5a895e2cfa4344e160/.test(tsw.search) && /lang=en/.test(tsw.search), JSON.stringify(tsw));
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await sleep(350);
const closed = await ev("({hidden:document.getElementById('evOverlay').hidden,search:location.search,modalOpen:document.body.classList.contains('modal-open')})");
check("ESC 关闭弹窗并保留语言参数", closed.hidden && !closed.modalOpen && /lang=en/.test(closed.search) && !/event=/.test(closed.search), JSON.stringify(closed));

// P2 全量翻译后该事件已有 mn 译文；为继续回归“缺失译文”路径，仅在本次测试页面加载时移除它的 mn 译文，不改生产代码/数据。
const strip = await send("Page.addScriptToEvaluateOnNewDocument", { source: "(function(){var _p=JSON.parse; JSON.parse=function(s,r){var v=_p(s,r); try{if(Array.isArray(v)&&v.length>100){v.forEach(function(e){if(e&&e.id==='9f940fa8bb02f4209426'&&e.tl){delete e.tl.mn;}});}}catch(e){} return v;};})();" });
await go(390, 844, true, "?lang=mn&event=9f940fa8bb02f4209426");
const miss = await ev("({missing:!!document.querySelector('.ev-transbar.missing'),text:(document.querySelector('.ev-transbar.missing')||{}).textContent||'',toggle:document.querySelectorAll('[data-tr-mode]').length,title:document.getElementById('evTitle').textContent})");
check("缺失译文明确提示原文、无切换按钮", miss.missing && miss.toggle === 0 && miss.text.includes("орос эх") && miss.title === "Заколдованная принцесса", JSON.stringify(miss));
await send("Page.removeScriptToEvaluateOnNewDocument", { identifier: strip.result.identifier });

// 4) 深链/分享携带 lang + event；event 在前
await go(390, 844, true, "?lang=ru");
const href = await ev("document.querySelector('#list .card .card-title').getAttribute('href')");
check("卡片深链 ?event=…&lang=… 可分享", href.indexOf("?event=") === 0 && href.indexOf("lang=ru") > 0, href);
await ev("document.querySelector('#list .card .card-title').click(); true"); await sleep(500);
await ev("(function(){window.__copied=''; try{Object.defineProperty(navigator,'clipboard',{value:{writeText:function(t){window.__copied=t; return Promise.resolve();}},configurable:true});}catch(e){} return true;})()");
await ev("document.getElementById('evShareBtn').click(); true"); await sleep(500);
const copied = await ev("window.__copied");
check("分享链接带 event 与 lang", copied.indexOf("?event=") >= 0 && copied.indexOf("lang=ru") >= 0, copied);
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await sleep(250);

// 5) skip link / 键盘 / 语言面板 Esc（新导航后从页面起点测试）
await go(390, 844, true, "?lang=ru");
await send("Page.bringToFront"); await sleep(200);
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }); await sleep(200);
const sk = await ev("({tag:document.activeElement.tagName,id:document.activeElement.id,top:Math.round(document.activeElement.getBoundingClientRect().top)})");
check("Tab 首站为可见 skip link", sk.tag === "A" && sk.id === "skipLink" && sk.top >= 0 && sk.top < 40, JSON.stringify(sk));
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 }); await sleep(250);
check("skip link 跳到搜索框", (await ev("document.activeElement.id")) === "q");

// 6) 无障碍关键状态
const a11y = await ev("(function(){var svgs=Array.from(document.querySelectorAll('svg')).filter(function(s){var r=s.getBoundingClientRect(); return r.width>1&&r.height>1&&s.offsetParent!==null&&s.getAttribute('aria-hidden')!=='true'&&!s.getAttribute('aria-label')&&!s.querySelector('title');}); return {skip:!!document.getElementById('skipLink'),svgs:svgs.length,h1:document.querySelectorAll('h1').length,tabs:Array.from(document.querySelectorAll('[role=tab][aria-selected]')).filter(function(b){return !b.closest('#tripSubnav');}).length,qchips:document.querySelectorAll('.qchip[aria-pressed]').length,toast:document.getElementById('toast').getAttribute('role'),noscript:Array.from(document.querySelectorAll('noscript')).some(function(n){return n.textContent.includes('events.csv')&&n.textContent.includes('data.json');}),gutter:getComputedStyle(document.documentElement).scrollbarGutter};})()");
    check("skip link/语义/tabs/chips/aria-live/noscript/gutter", a11y.skip && a11y.h1 === 1 && a11y.tabs === 4 && a11y.qchips === 10 && a11y.toast === "status" && a11y.noscript && a11y.gutter === "stable", JSON.stringify(a11y));
check("装饰 SVG 全部 aria-hidden（可见区）", a11y.svgs === 0, "剩余 " + a11y.svgs);

// 7) 离线条
await ev("try{Object.defineProperty(navigator,'onLine',{get:function(){return false},configurable:true});}catch(e){}; window.dispatchEvent(new Event('offline')); true"); await sleep(350);
const off = await ev("({hidden:document.getElementById('offlineBar').hidden,title:document.getElementById('offlineTitle').textContent,btn:document.getElementById('offlineRetry').textContent})");
check("离线条显示并说明保存数据", !off.hidden && off.title.length > 3 && off.btn.length > 2, JSON.stringify(off));
await ev("try{Object.defineProperty(navigator,'onLine',{get:function(){return true},configurable:true});}catch(e){}; window.dispatchEvent(new Event('online')); true"); await sleep(250);

// 8) 自动识别优先级
let sid = null;
async function override(arr) { if (sid) await send("Page.removeScriptToEvaluateOnNewDocument", { identifier: sid }); const r = await send("Page.addScriptToEvaluateOnNewDocument", { source: `try{Object.defineProperty(navigator,'languages',{get:function(){return ${JSON.stringify(arr)};},configurable:true}); Object.defineProperty(navigator,'language',{get:function(){return ${JSON.stringify(arr[0] || "ru")};},configurable:true});}catch(e){}` }); sid = r.result.identifier; }
async function nav(qs) {
  let t0 = 0; try { t0 = await ev("performance.timeOrigin"); } catch (e) {}
  await send("Page.navigate", { url: BASE + qs + "&_=" + Date.now() });
  for (let i = 0; i < 250; i++) {
    await sleep(80);
    try {
      if (await ev(`performance.timeOrigin !== ${t0} && document.readyState === "complete" && !!window.__p1Ready && !!window.__p1Test && !document.documentElement.classList.contains("i18n-pending")`)) break;
    } catch (e) {}
  }
  await sleep(250);
  return await ev("({lang:document.documentElement.lang,saved:localStorage.getItem('be_lang_v2'),search:location.search})");
}
await override(["fr-FR", "en"]);
await go(390, 844, true, "?lang=ru"); await ev("try{localStorage.clear();}catch(e){}; true");
const d1 = await nav("?x=1"); check("无记忆/无 URL → 浏览器语言 fr", d1.lang === "fr" && d1.saved === null && /lang=fr/.test(d1.search), JSON.stringify(d1));
await ev("try{localStorage.setItem('be_lang_v2','zh');}catch(e){}; true");
const d2 = await nav("?x=2"); check("已记忆 zh 优先于浏览器 fr", d2.lang === "zh", JSON.stringify(d2));
const d3 = await nav("?lang=ar&x=3"); check("URL ?lang=ar 优先于记忆 zh 并写入记忆", d3.lang === "ar" && d3.saved === "ar", JSON.stringify(d3));
await override(["de-DE"]);
await ev("try{localStorage.removeItem('be_lang_v2');}catch(e){}; true");
const d3b = await nav("?x=3b"); check("P28 新增语言：浏览器 de-DE 自动识别 → de", d3b.lang === "de" && /lang=de/.test(d3b.search), JSON.stringify(d3b));
await override(["eo-EO"]);
await ev("try{localStorage.removeItem('be_lang_v2');}catch(e){}; true");
const d4 = await nav("?x=4"); check("浏览器语言不支持（eo-EO）→ ru", d4.lang === "ru", JSON.stringify(d4));
if (sid) await send("Page.removeScriptToEvaluateOnNewDocument", { identifier: sid });
await go(390, 844, true, "?lang=ru"); await ev("try{localStorage.clear();}catch(e){}; true");

check("无 JS 运行时异常", errs.length === 0, JSON.stringify(errs).slice(0, 200));
const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) { console.log("失败项: " + bad.map(x => x.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
