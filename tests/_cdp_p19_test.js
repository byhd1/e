// P19 地区免费/收费细分本地回归：州/城市表 免费·收费·未细分、汇总、口径说明、三语、390、只读
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const ARC = JSON.parse(fs.readFileSync("docs/pageviews-history.json", "utf-8"));
const G = ARC.geo || {};
const RMAP = Object.fromEntries((G.regions || []).map(r => [r.id, r]));
const CMAP = Object.fromEntries((G.cities || []).map(c => [c.id, c]));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = []; let reqs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Network.requestWillBeSent") reqs.push(m.params.request.url); if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 160)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
const abGet = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/get/")).length;
const abHit = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/hit/")).length;
const cjk = async () => ev("(function(){var out=[];var w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,null),n;while(n=w.nextNode()){var p=n.parentElement;if(!p||p.closest('.lang-sw,script,style,noscript'))continue;if(/[\\u3400-\\u9fff]/.test(n.nodeValue))out.push(n.nodeValue.trim().slice(0,40));}return out;})()");
const read = async () => ev("(function(){var rs=Array.from(document.querySelectorAll('#regionList tr.reg'));var cs=Array.from(document.querySelectorAll('#cityList tr'));var cells=function(t){return Array.from(t.children).map(function(x){return x.textContent.replace(/\\s+/g,' ').trim();});};return {sum:document.getElementById('geoSum').textContent.replace(/\\s+/g,' ').trim(),free:document.getElementById('geoFree').textContent.trim(),paid:document.getElementById('geoPaid').textContent.trim(),unsplit:document.getElementById('geoUnsplit').textContent.trim(),heads:rs[0]?Array.from(rs[0].closest('table').querySelectorAll('thead th')).map(function(x){return x.textContent.trim();}):[],cityHeads:cs[0]?Array.from(cs[0].closest('table').querySelectorAll('thead th')).map(function(x){return x.textContent.trim();}):[],reg:Object.fromEntries(rs.map(function(t){return [t.getAttribute('data-rid'),cells(t)];})),city:cs.map(cells),on:(document.querySelector('#regionList tr.reg.on')||{}).getAttribute?(document.querySelector('#regionList tr.reg.on')||{}).getAttribute('data-rid'):'',note:(document.getElementById('geoSplitNote')||{}).textContent||'',docW:document.documentElement.scrollWidth,innerW:innerWidth};})()");
const same = (row, rec, pctDen) => row && row.length === 6 && Number(row[1]) === rec.pv && Number(row[2]) === (rec.free ?? 0) && Number(row[3]) === (rec.paid ?? 0) && Number(row[4]) === (rec.unsplit ?? rec.pv) && row[5] === (pctDen ? Math.round(rec.pv / pctDen * 100) : 0) + "%";
async function waitDash() { for (let i = 0; i < 100; i++) { const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('#regionList tr.reg').length===8&&document.getElementById('geoFree').textContent.trim()!=='—';})()").catch(() => false); if (ok) return true; await sleep(150); } return false; }
async function waitLang(lang, extra = 700) { const q = "(function(){return document.documentElement.lang==='" + lang + "'&&document.querySelectorAll('#regionList tr.reg').length===8&&document.getElementById('geoFree').textContent.trim()!=='—';})()"; await sleep(1900); for (let i = 0; i < 100; i++) { const ok = await ev(q).catch(() => false); if (ok) { await sleep(extra); if (await ev(q).catch(() => false)) return true; } await sleep(150); } return false; }
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1050, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
// ---------- ZH ----------
reqs = []; await send("Page.navigate", { url: "http://127.0.0.1:8765/" + ACC.filename + "?lang=zh&p19=" + Date.now() + "#k=" + encodeURIComponent(ACC.key) }); await sleep(1800); await waitDash(); await sleep(350);
let R = await read();
const totalAll = (G.regions || []).reduce((s, r) => s + r.pv, 0);
const tf = (G.regions || []).reduce((s, r) => s + (r.free || 0), 0), tp2 = (G.regions || []).reduce((s, r) => s + (r.paid || 0), 0), tu = (G.regions || []).reduce((s, r) => s + (r.unsplit ?? r.pv), 0);
const zhHeads = ["州 / 直辖市", "浏览", "免费", "收费", "未细分", "占比"];
check("P19 中文看板：州表/城市表新增 免费·收费·未细分 列（6 列）+ 顶部三格汇总 + 口径说明", JSON.stringify(R.heads) === JSON.stringify(zhHeads) && JSON.stringify(R.cityHeads) === JSON.stringify(["城市", "浏览", "免费", "收费", "未细分", "州内占比"]) && R.free === String(tf) && R.paid === String(tp2) && R.unsplit === String(tu) && R.note.includes("2026-12-20") && R.note.includes("未细分"), JSON.stringify({ heads: R.heads, cityHeads: R.cityHeads, free: R.free, paid: R.paid, unsplit: R.unsplit, note: R.note.slice(0, 60) }));
check("P19 州行数值与归档逐项一致（8 州；pv=free+paid+unsplit；合计 " + totalAll + "）", Object.keys(RMAP).every(id => same(R.reg[id], RMAP[id], totalAll)) && Object.keys(R.reg).length === 8, JSON.stringify(R.reg));
const top = (G.regions || []).slice().sort((a, b) => (b.pv || 0) - (a.pv || 0))[0];
check("P19 默认选中最高浏览州；城市行数值与归档一致；州内占比正确", R.on === top.id && R.city.length >= 1 && R.city.every(row => { const name = row[0]; const cm = (G.cities || []).filter(c => c.region === top.id && c.pv > 0).sort((a, b) => b.pv - a.pv); return cm.some(c => row[1] === String(c.pv) && row[2] === String(c.free ?? 0) && row[3] === String(c.paid ?? 0) && row[4] === String(c.unsplit ?? c.pv) && row[5] === (top.pv ? Math.round(c.pv / top.pv * 100) : 0) + "%" && name.indexOf(c.zh.slice(0, 2)) >= 0); }), JSON.stringify({ on: R.on, top: top.id, city: R.city }));
// drilldown Minsk region
await ev("document.querySelector('#regionList tr.reg[data-rid=\"minsk\"]').click(); true"); await sleep(500);
let D = await read(); const bCity = CMAP["borisov"] || { pv: 0 };
check("P19 下钻明斯克州：城市行含鲍里索夫且 免费/收费/未细分 与归档一致", D.on === "minsk" && D.city.some(row => row[0].includes("鲍里索夫") && Number(row[1]) === bCity.pv && Number(row[2]) === (bCity.free || 0) && Number(row[3]) === (bCity.paid || 0) && Number(row[4]) === (bCity.unsplit ?? bCity.pv)), JSON.stringify(D.city));
check("P19 看板只读：仍 5 个 Abacus /get + 0 /hit；无 JS 异常", abGet() === 5 && abHit() === 0 && errs.length === 0, `get=${abGet()} hit=${abHit()} errs=${errs.length}`);
await ev("document.getElementById('geoTitle').scrollIntoView({block:'start'}); true"); await sleep(350); await shot("p19_geo_zh_1280.png");
// ---------- RU ----------
await ev("document.querySelector('#langSw button[data-lang=ru]').click(); true"); await waitLang("ru");
let RU = await read(); const ruCJK = await cjk();
check("P19 俄语：州/城市表头 免费/收费/未细分 已翻译，无中文残留，数值不变", JSON.stringify(RU.heads) === JSON.stringify(["Область / Минск", "Просмотры", "Беспл.", "Платно", "Неразд.", "Доля"]) && JSON.stringify(RU.cityHeads) === JSON.stringify(["Город", "Просмотры", "Беспл.", "Платно", "Неразд.", "Доля в области"]) && ruCJK.length === 0 && RU.free === String(tf) && RU.paid === String(tp2) && RU.unsplit === String(tu) && RU.note.includes("2026-12-20"), JSON.stringify({ heads: RU.heads, cityHeads: RU.cityHeads, cjk: ruCJK }));
await ev("document.getElementById('geoTitle').scrollIntoView({block:'start'}); true"); await sleep(350); await shot("p19_geo_ru_1280.png");
// ---------- EN ----------
await ev("document.querySelector('#langSw button[data-lang=en]').click(); true"); await waitLang("en");
let EN = await read(); const enCJK = await cjk();
check("P19 英语：State headers/Free/Paid/Unsplit 已翻译，无中文残留，数值不变", JSON.stringify(EN.heads) === JSON.stringify(["Region / Minsk City", "Views", "Free", "Paid", "Unsplit", "Share"]) && JSON.stringify(EN.cityHeads) === JSON.stringify(["City", "Views", "Free", "Paid", "Unsplit", "Share in region"]) && enCJK.length === 0 && EN.free === String(tf) && EN.paid === String(tp2) && EN.unsplit === String(tu), JSON.stringify({ heads: EN.heads, cityHeads: EN.cityHeads, cjk: enCJK }));
await ev("document.getElementById('geoTitle').scrollIntoView({block:'start'}); true"); await sleep(350); await shot("p19_geo_en_1280.png");
// ---------- mobile RU + EN: no overflow ----------
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true }); await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 }); await sleep(700);
const MR = await ev("({lang:document.documentElement.lang,iw:innerWidth,docW:document.documentElement.scrollWidth,reg:document.querySelectorAll('#regionList tr.reg').length})");
check("P19 英语 390：无横向溢出、州表 8 行", MR.lang === "en" && MR.iw === 390 && MR.docW <= 390 && MR.reg === 8, JSON.stringify(MR));
await ev("document.querySelector('#langSw button[data-lang=ru]').click(); true"); await waitLang("ru", 600);
const MU = await ev("({lang:document.documentElement.lang,iw:innerWidth,docW:document.documentElement.scrollWidth,reg:document.querySelectorAll('#regionList tr.reg').length,wrap:document.getElementById('regionList').closest('.tscroll').scrollWidth>0})");
check("P19 俄语 390：无横向溢出、州表 8 行、可横向滚动表容器", MU.lang === "ru" && MU.iw === 390 && MU.docW <= 390 && MU.reg === 8 && MU.wrap, JSON.stringify(MU));
await ev("document.getElementById('geoTitle').scrollIntoView({block:'start'}); true"); await sleep(350); await shot("p19_geo_ru_390.png");
check("P19 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
