// P12 站长私密浏览统计：本地不计数、看板口令门禁、解锁/刷新/锁定、响应式、不公开入口
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ACC = JSON.parse(fs.readFileSync("p12_audit/owner_access.json", "utf-8"));
const OWNER = ACC.filename, KEY = ACC.key;
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = []; let reqs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 160)); if (m.method === "Network.requestWillBeSent") reqs.push(m.params.request.url); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
const abacusHits = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/hit/")).length;
const abacusAll = () => reqs.filter(u => u.includes("abacus.jasoncameron.dev/")).length;
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
async function nav(url, waitMs = 900) { reqs = []; await send("Page.navigate", { url }); await sleep(waitMs); }
async function waitDash(ms = 8000) {
  for (let i = 0; i < ms / 150; i++) {
    const ok = await ev("(function(){var d=document.getElementById('dash');return !!d&&!d.hidden&&!d.classList.contains('loading')&&document.querySelectorAll('#bars .bcol').length>=1&&document.getElementById('sTotal').textContent.trim()!=='—';})()").catch(() => false);
    if (ok) return true; await sleep(150);
  }
  return false;
}
const BASE = "http://127.0.0.1:8765/";
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
await send("Emulation.setTouchEmulationEnabled", { enabled: false });

// ---------- 1) 本地首页不计数、不显示、不链接看板 ----------
await nav(BASE + "index.html?lang=zh&p12=" + Date.now(), 1200);
for (let i = 0; i < 80; i++) { try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} await sleep(80); }
await sleep(1600); // 给追踪脚本充足时间（若误触发会出现 hit 请求）
const I = await ev(`(function(){var vn=document.getElementById('viewNote');var r=vn?vn.getBoundingClientRect():null;return {p11:!!document.querySelector('.hero-art [data-landmark]'),vn:vn?vn.textContent.replace(/\\s+/g,' ').trim():'',vnVis:!!vn&&r.height>0,links:Array.from(document.querySelectorAll('a[href]')).filter(function(a){return /owner-/.test(a.getAttribute('href')||'');}).length,gate:!!document.getElementById('gate'),dash:!!document.getElementById('dash'),scripts:document.scripts.length,docW:document.documentElement.scrollWidth,innerW:innerWidth};})()`);
check("P12 本地首页：P11 真实地标仍在；页脚匿名计数说明可见；不显示数字、不含看板门禁、不链接看板", I.p11 && I.vnVis && /匿名浏览计数/.test(I.vn) && /仅站长可见/.test(I.vn) && I.links === 0 && !I.gate && !I.dash && I.docW <= I.innerW + 1, JSON.stringify(I));
check("P12 本地预览不计数（hostname 守卫）：无任何 abacus /hit 请求", abacusHits() === 0 && abacusAll() === 0, `hits=${abacusHits()} all=${abacusAll()}`);
await ev("document.getElementById('viewNote').scrollIntoView(); true"); await sleep(350); await shot("p12_index_viewnote_1280.png");

// ---------- 2) 看板门禁（无口令 / 错口令） ----------
await nav(BASE + OWNER + "?z=" + Date.now() + "&lang=zh", 800); await ev("localStorage.clear(); sessionStorage.clear(); true");
await nav(BASE + OWNER + "?z=" + Date.now() + "2&lang=zh", 1200);
let G = await ev("({gate:!document.getElementById('gate').hidden,dash:!document.getElementById('dash').hidden,title:document.title,rob:document.querySelector('meta[name=robots]').content,imgs:document.images.length,ext:[...document.querySelectorAll('script[src],link[rel=stylesheet],img[src]')].length,err:document.getElementById('gateErr').textContent})");
check("P12 看板未公开入口：无口令只显示门禁，不拉计数、无图片/外链资源、noindex", G.gate && !G.dash && G.rob.includes("noindex") && G.rob.includes("nofollow") && G.imgs === 0 && G.ext === 0 && abacusAll() === 0, JSON.stringify(G));
await shot("p12_gate_1280.png");
await ev("document.getElementById('gateKey').value='wrong-pass'; document.getElementById('gateBtn').click(); true"); await sleep(600);
const W = await ev("({gate:!document.getElementById('gate').hidden,err:document.getElementById('gateErr').textContent})");
check("P12 看板错口令：提示“口令不对”，仍停在门禁、不拉计数", W.gate && /口令不对/.test(W.err) && abacusAll() === 0, JSON.stringify(W));

// ---------- 3) 正确口令通过链接解锁（fresh full navigation） ----------
await nav(BASE + OWNER + "?z=" + Date.now() + "3&lang=zh#k=" + encodeURIComponent(KEY), 2400);
await waitDash();
const D = await ev(`(function(){var bars=document.querySelectorAll('#bars .bcol');var rows=document.querySelectorAll('#tbody tr');var err=document.getElementById('errbar');var lk=document.getElementById('lockBtn');var nums=['sToday','sTodayUv','sTotal','sTotalUv'].map(function(id){return document.getElementById(id).textContent.trim();});return {gate:!document.getElementById('gate').hidden,dash:!document.getElementById('dash').hidden,bars:bars.length,rows:rows.length,nums:nums,errHidden:err.hidden,err:err.textContent,lockVis:!!lk&&!lk.hidden,hash:location.hash,stored:!!localStorage.getItem('p12owner'),docW:document.documentElement.scrollWidth,innerW:innerWidth,sub:document.getElementById('chartSub').textContent,peak:document.getElementById('chartPeak').textContent,meta:document.querySelector('meta[name=robots]').content,ranges:document.querySelectorAll('#ranges .range').length,unit:document.getElementById('chartUnit').textContent,arch:document.getElementById('archBox').textContent.replace(/\\s+/g,' ').trim(),aRange:document.getElementById('aRange').textContent,csv:!!document.getElementById('csvBtn'),json:(document.getElementById('jsonLink')||{}).getAttribute('href'),git:(document.getElementById('gitLink')||{}).getAttribute('href')};})()`);
check("P12.1 正确口令（链接 #k=）解锁：看板显示归档趋势（≥1 根柱）+ 月度归档 + 四项数字 + 5 个区间 + 留存信息/CSV/JSON/Git 链接", !D.gate && D.dash && D.bars >= 1 && D.rows >= 1 && D.nums.every(x => /^[\d,]+$/.test(x)) && D.errHidden && D.lockVis && D.hash === "" && D.stored && D.docW <= D.innerW + 1 && D.ranges === 5 && /≥1 年/.test(D.arch) && /2026-12-19/.test(D.aRange) && D.csv && D.json === "./pageviews-history.json" && /commits\/main\/docs\/pageviews-history\.json/.test(D.git), JSON.stringify(D));
check("P12.1 看板只读：仅 5 个 Abacus /get（累计/今日）+ 同源归档 JSON；无 /hit、无其他外链", abacusHits() === 0 && abacusAll() === 5 && reqs.some(u => u.includes("127.0.0.1:8765/pageviews-history.json")) && reqs.filter(u => u.startsWith("http") && !u.includes("127.0.0.1:8765") && !u.includes("abacus.jasoncameron.dev/get/")).length === 0, `all=${abacusAll()} hits=${abacusHits()}`);
await shot("p12_dash_1280.png");
await sleep(600);

// ---------- 4) 刷新按钮 / 口令输入框解锁 / 锁定 ----------
await ev("document.getElementById('reload').click(); true"); await sleep(1500);
const R = await ev("({bars:document.querySelectorAll('#bars .bcol').length,txt:document.getElementById('sTotal').textContent})");
check("P12.1 刷新按钮：点击后归档趋势/数字仍正常（5 秒节流内复用当前数据）", R.bars >= 1 && /^[\d,]+$/.test(R.txt), JSON.stringify(R));
await ev("document.getElementById('lockBtn').click(); true"); await sleep(1300);
const L = await ev("({gate:!document.getElementById('gate').hidden,dash:!document.getElementById('dash').hidden,ls:localStorage.getItem('p12owner')})");
check("P12 锁定：清除本地口令并回到门禁", L.gate && !L.dash && L.ls === null, JSON.stringify(L));
await ev("document.getElementById('gateKey').value=" + JSON.stringify(KEY) + "; document.getElementById('gateKey').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); true"); await sleep(2000);
await waitDash();
const E = await ev("({gate:!document.getElementById('gate').hidden,dash:!document.getElementById('dash').hidden,bars:document.querySelectorAll('#bars .bcol').length})");
check("P12 门禁输入口令 + 回车也能解锁", !E.gate && E.dash && E.bars >= 1, JSON.stringify(E));

// ---------- 5) 手机 390 响应式 ----------
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
await send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
await nav(BASE + OWNER + "?z=" + Date.now() + "m&lang=zh", 2200);
await waitDash();
const M = await ev("({gate:!document.getElementById('gate').hidden,dash:!document.getElementById('dash').hidden,bars:document.querySelectorAll('#bars .bcol').length,rows:document.querySelectorAll('#tbody tr').length,docW:document.documentElement.scrollWidth,innerW:innerWidth,top:Math.round(document.getElementById('stats').getBoundingClientRect().top)})");
check("P12.1 看板 390 手机：已登录直接显示；归档趋势 + 月度表；无横向溢出", M.dash && !M.gate && M.bars >= 1 && M.rows >= 1 && M.docW <= M.innerW + 1, JSON.stringify(M));
await shot("p12_dash_390.png");
await ev("document.getElementById('lockBtn').click(); true"); await sleep(1200); await shot("p12_gate_390.png");
const MG = await ev("({gate:!document.getElementById('gate').hidden,docW:document.documentElement.scrollWidth,innerW:innerWidth})");
check("P12 看板 390 门禁：无横向溢出", MG.gate && MG.docW <= MG.innerW + 1, JSON.stringify(MG));

check("P12 全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs.slice(0, 4)));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
