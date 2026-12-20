// P28 浏览器回归：76 语种选项、搜索、真实新增语言 UI/日期/活动标题、移动端、截图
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
const SHOTS = "p12_audit/shots";
fs.mkdirSync(SHOTS, { recursive: true });
async function shot(name) {
  const r = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(SHOTS + "/" + name, Buffer.from(r.result.data, "base64"));
  console.log("SHOT " + SHOTS + "/" + name);
}
async function go(w, h, mobile, qs, wait = 500) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Emulation.setTouchEmulationEnabled", { enabled: !!mobile, maxTouchPoints: 5 });
  await send("Page.navigate", { url: BASE + qs + "&_=" + Date.now() });
  for (let i = 0; i < 80; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(wait);
}
function siteJson(id) {
  const html = fs.readFileSync("site/index.html", "utf8");
  const m = html.match(new RegExp('<script[^>]*\\bid="' + id + '"[^>]*\\btype="application/json"[^>]*>([\\s\\S]*?)</script>'));
  if (!m) throw new Error("site/index.html missing " + id);
  return JSON.parse(m[1]);
}
const UI = siteJson("ui-data");
const EVENTS = siteJson("events-data");
const CAT = JSON.parse(fs.readFileSync("config/languages.json", "utf8")).languages;
const CJK = /[\u3400-\u9fff]/;

await send("Page.bringToFront");
await go(1280, 1000, false, "?lang=zh&nostats=1", 500);
await ev("try{localStorage.clear();}catch(e){}; true");
await go(1280, 1000, false, "?lang=zh&nostats=1", 400);

// ================= 1) 语言面板：76 选项、滚动、质量标记、搜索 =================
const t0 = await ev("({n:window.__p1Test.langs.length,uniq:new Set(window.__p1Test.langs).size,lang:window.__p1Test.lang})");
check("__p1Test.langs = 76（无重复）", t0.n === 76 && t0.uniq === 76 && t0.lang === "zh", JSON.stringify(t0));
await ev("document.getElementById('langBtn').click(); true"); await sleep(400);
const lp = await ev("(function(){var l=document.getElementById('langList');var o=Array.from(document.querySelectorAll('.lang-option'));return {hidden:document.getElementById('langPanel').hidden,count:o.length,focus:document.activeElement.id,aria:document.getElementById('langBtn').getAttribute('aria-label'),flags:o.some(function(x){return /[\\u{1F1E6}-\\u{1F1FF}]{2}/u.test(x.textContent);}),q:o.filter(function(x){return x.querySelector('.lang-q');}).length,sh:l.scrollHeight,ch:l.clientHeight,ov:getComputedStyle(l).overflowY,hasScroll:l.scrollHeight>l.clientHeight+20,zero:o.filter(function(x){return !x.textContent.trim();}).length};})()");
check("语言面板：76 项、搜索聚焦、可滚动、5 个待校对标记、无国旗", !lp.hidden && lp.count === 76 && lp.focus === "langSearch" && lp.hasScroll && lp.q === 5 && !lp.flags && lp.zero === 0, JSON.stringify(lp));
await shot("p28_lang_panel_zh_1280.png");

async function search(q) {
  await ev("(function(){var s=document.getElementById('langSearch'); s.value=" + JSON.stringify(q) + "; s.dispatchEvent(new Event('input',{bubbles:true})); return true;})()");
  await sleep(160);
  return await ev("Array.from(document.querySelectorAll('.lang-option')).map(function(x){return x.getAttribute('data-lang');})");
}
const searches = [["德语", ["de"]], ["German", ["de"]], ["日本", ["ja"]], ["朝鲜", ["ko"]],
  ["Kyrgyz", ["ky"]], ["Tetum", ["tet"]], ["kaa", ["kaa"]], ["Qaraqalpaqsha", ["kaa"]],
  ["Thailand", []], ["ไทย", ["th"]], ["Հայերեն", ["hy"]], ["ქართული", ["ka"]]];
const sbad = [];
for (const [q, want] of searches) {
  const got = await search(q);
  if (JSON.stringify(got) !== JSON.stringify(want)) sbad.push(q + "=>" + JSON.stringify(got));
}
check("搜索：中文/英文/母语/代码均可命中（德/日/朝/吉/德顿/卡拉卡尔帕克…）", sbad.length === 0, sbad.join("; ") || "12 queries OK");
await search("德语"); await sleep(200);
await shot("p28_lang_search_zh_1280.png");

// ================= 2) 切到德语：UI/日期/标题/无 CJK/记忆 =================
await ev("document.querySelector('.lang-option[data-lang=\"de\"]').click(); true"); await sleep(1100);
const de = await ev("(function(){var u=JSON.parse(document.getElementById('ui-data').textContent).de.strings;var tabs=Array.from(document.querySelectorAll('.tabs .tab')).map(function(x){return x.textContent.trim();});var body=document.getElementById('main').innerText;return {lang:document.documentElement.lang,search:location.search,title:document.title,site:document.getElementById('siteTitle').textContent,sub:document.getElementById('subLine').textContent,ph:document.getElementById('q').getAttribute('placeholder'),tabs:tabs,exp:u,d1:window.__p1Test.date('2026-12-18'),w1:window.__p1Test.weekday('2026-12-18'),cards:document.querySelectorAll('#list .card').length,cjk:CJKRE.test(body),saved:localStorage.getItem('be_lang_v2'),panelHidden:document.getElementById('langPanel').hidden};})()"
  .replace("CJKRE", String(CJK)));
const tabsOk = JSON.stringify(de.tabs) === JSON.stringify([de.exp.tabEvents, de.exp.tabNew, de.exp.tabTrip, de.exp.tabInfo]);
const deDate = new Intl.DateTimeFormat("de-DE", { day: "numeric", month: "long" }).format(new Date(2026, 11, 18));
const deWd = new Intl.DateTimeFormat("de-DE", { weekday: "short" }).format(new Date(2026, 11, 18));
const deWdCap = deWd.charAt(0).toUpperCase() + deWd.slice(1);
check("切到 de：html lang / 标题 / 副标题 / 搜索占位 / 4 个 Tab 与 UI 译文一致", de.lang === "de" && de.site === de.exp.siteTitle && de.sub.indexOf(de.exp.subtitle) === 0 && de.ph === de.exp.searchPh && tabsOk && de.cards > 20 && de.panelHidden && de.saved === "de" && /lang=de/.test(de.search), JSON.stringify({ lang: de.lang, site: de.site, sub: de.sub, ph: de.ph, tabs: de.tabs, cards: de.cards }));
check("de 日期自然变格（18. Dezember）与星期（Fr）", de.d1 === deDate && de.d1 === "18. Dezember" && de.w1 === deWdCap, de.d1 + " / " + de.w1);
check("de 主内容区无中文残留（非 ja）", !de.cjk, "CJK=" + de.cjk);
await shot("p28_de_page_1280.png");

// 记住语言：不再带 ?lang 仍为德语
await go(1280, 1000, false, "?nostats=1", 450);
const mem = await ev("({lang:document.documentElement.lang,site:document.getElementById('siteTitle').textContent,saved:localStorage.getItem('be_lang_v2')})");
check("切换后刷新/无 ?lang 仍记忆 de", mem.lang === "de" && mem.saved === "de" && mem.site === de.exp.siteTitle, JSON.stringify(mem));

// 活动弹窗：标题为德语译文，不是俄文/中文
const evTarget = EVENTS.find(e => e.id === "52f853e465ebf2883a1d") || EVENTS.find(e => e.tl && e.tl.de);
await go(1280, 1000, false, "?lang=de&nostats=1&event=" + evTarget.id, 700);
const dm = await ev("({open:!document.getElementById('evOverlay').hidden,title:document.getElementById('evTitle').textContent,note:(document.querySelector('.ev-tr-note')||{}).textContent||'',body:document.body.innerText})");
check("de 活动弹窗标题 = 德语译文（非俄文/中文）", dm.open && dm.title === evTarget.tl.de && dm.title !== evTarget.t && !CJK.test(dm.title) && !CJK.test(dm.note), JSON.stringify({ want: evTarget.tl.de, got: dm.title, note: dm.note.slice(0, 60) }));
await shot("p28_de_event_1280.png");
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await sleep(250);

// ================= 3) 代表语种：UI 标题、Tab、日期、星期、无 CJK =================
const LOCALE = Object.fromEntries(CAT.filter(x => x.locale).map(x => [x.code, x.locale]));
const reps = ["ja", "th", "ky", "el", "kaa", "tet", "vi", "hy", "ka", "fil", "sv", "hu"];
// Chrome 内置 ICU 缺数据 / 月份坏格式的语种：模板用本地翻译的月份、星期手动格式化（与 kaa/tet 一致）
const MANUAL_DATE = new Set(["kaa", "tet", "sq", "hy", "az", "bs", "fo", "gl", "ka", "kl", "is", "ga", "lb", "mk", "mt", "se", "rm", "gd", "cy", "eu", "ky", "tg", "km", "lo", "my"]);
const rbad = [];
for (const lg of reps) {
  await go(390, 844, true, "?lang=" + lg + "&nostats=1", 350);
  const r = await ev("(function(){var u=JSON.parse(document.getElementById('ui-data').textContent)[" + JSON.stringify(lg) + "].strings;var tabs=Array.from(document.querySelectorAll('.tabs .tab')).map(function(x){return x.textContent.trim();});return {lang:document.documentElement.lang,site:document.getElementById('siteTitle').textContent,sub:document.getElementById('subLine').textContent,ph:document.getElementById('q').getAttribute('placeholder'),tabs:tabs,d1:window.__p1Test.date('2026-12-18'),w1:window.__p1Test.weekday('2026-12-18'),cjk:CJKRE.test(document.getElementById('main').innerText),sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};})()".replace("CJKRE", String(CJK)));
  const exp = UI[lg].strings;
  const tabsOk2 = JSON.stringify(r.tabs) === JSON.stringify([exp.tabEvents, exp.tabNew, exp.tabTrip, exp.tabInfo]);
  const bad = [];
  if (r.lang !== lg) bad.push("lang");
  if (r.site !== exp.siteTitle || r.sub.indexOf(exp.subtitle) !== 0 || r.ph !== exp.searchPh) bad.push("ui");
  if (!tabsOk2) bad.push("tabs=" + r.tabs.join("/"));
  if (lg !== "ja" && r.cjk) bad.push("CJK-main");
  if (MANUAL_DATE.has(lg)) {
    const ex = "18 " + UI[lg].months[11];
    if (r.d1 !== ex) bad.push("d1=" + r.d1 + " want " + ex);
    if (r.w1 !== UI[lg].weekdays[5]) bad.push("w1=" + r.w1);
  } else {
    if (!r.d1.includes("18")) bad.push("d1=" + r.d1);
    if (lg !== "ja" && CJK.test(r.d1)) bad.push("d1CJK");
    if (!r.w1) bad.push("w1");
    if (lg === "ja" && (r.d1 !== "12月18日" || r.w1 !== "金")) bad.push("jaDate=" + r.d1 + "/" + r.w1);
    if (["el"].includes(lg) && !/[\u0370-\u03ff]/.test(r.d1)) bad.push("elScript");
    if (["ky"].includes(lg) && !/[\u0400-\u04ff]/.test(r.d1)) bad.push("kyScript");
  }
  if (r.sw > r.cw + 1) bad.push("overflow " + r.sw + ">" + r.cw);
  if (bad.length) rbad.push(lg + ": " + bad.join(", "));
  console.log("  " + lg + " | " + [r.site, r.ph, r.d1, r.w1, "tabs=" + r.tabs.join("/")].join(" | "));
  if (lg === "kaa") await shot("p28_kaa_390.png");
  if (lg === "ja") await shot("p28_ja_390.png");
  if (lg === "th") await shot("p28_th_390.png");
}
check("12 个代表语种：标题/副标题/搜索/Tab/日期/星期正确、主区无中文回退、390 无横溢", rbad.length === 0, rbad.join("; ") || "12/12 OK");

// ================= 4) 日语弹窗 + 卡拉卡尔帕克 UI 文本真实（非拉丁回退） =================
const jaTarget = EVENTS.find(e => e.id === "52f853e465ebf2883a1d") || EVENTS.find(e => e.tl && e.tl.ja);
await go(1280, 1000, false, "?lang=ja&nostats=1&event=" + jaTarget.id, 650);
const jm = await ev("({open:!document.getElementById('evOverlay').hidden,title:document.getElementById('evTitle').textContent,note:(document.querySelector('.ev-tr-note')||{}).textContent||''})");
check("ja 活动弹窗标题 = 日语译文且含假名", jm.open && jm.title === jaTarget.tl.ja && /[\u3040-\u30ff]/.test(jm.title) && !/[\u0400-\u04ff]/.test(jm.title), jm.title);
await shot("p28_ja_event_1280.png");
await ev("document.getElementById('langCloseBtn') && document.getElementById('langCloseBtn').click(); true"); // no-op if absent
await go(1280, 1000, false, "?lang=ru&nostats=1", 350);
await ev("try{localStorage.clear();}catch(e){}; true");

check("无 JS 运行时异常", errs.length === 0, JSON.stringify(errs).slice(0, 300));
const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) { console.log("失败项: " + bad.map(x => x.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
