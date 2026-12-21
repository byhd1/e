// P3 浏览器回归：DOM 瘦身、CSS mask 图标可见、无内联卡片 SVG、单文件离线基础（本地 8765 + Chrome 9222）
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
async function go(w, h, mobile, qs, wait = 500) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html" + qs + "&_=" + Date.now() });
  for (let i = 0; i < 100; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(wait);
}
await send("Page.bringToFront");
await go(1280, 900, false, "?lang=ru");
const d = await ev(`(function(){
  var clock=document.querySelector('#list .card .ico-clock'), pin=document.querySelector('#list .card .ico-pin'), venue=document.querySelector('#list .card .ico-venue'), copy=document.querySelector('#list .card .copy-btn .ico');
  var cs=clock?getComputedStyle(clock):null;
  function box(x){if(!x)return null;var r=x.getBoundingClientRect();return {w:Math.round(r.width),h:Math.round(r.height)};}
  return {all:document.querySelectorAll('*').length,svg:document.querySelectorAll('svg').length,cardSvg:document.querySelectorAll('#list .card svg').length,cards:document.querySelectorAll('#list .card').length,
    clockN:document.querySelectorAll('.ico-clock').length,venueN:document.querySelectorAll('.ico-venue').length,pinN:document.querySelectorAll('.ico-pin').length,copyN:document.querySelectorAll('.ico-copy').length,
    clockMask:cs?cs.maskImage.slice(0,28):'',clockBg:cs?cs.backgroundColor:'',clock:box(clock),pin:box(pin),venue:box(venue),copy:box(copy),
    imgs:document.querySelectorAll('img').length,scripts:document.scripts.length,styles:document.querySelectorAll('style').length,
    cardNodes:(function(){var c=document.querySelector('#list .card');return c?c.querySelectorAll('*').length:0})(),
    docW:document.documentElement.scrollWidth,innerW:innerWidth,
    extResources:[...document.querySelectorAll('script[src],link[rel=stylesheet],img[src]')].map(function(x){return x.src||x.href;})};
})()`);
    check("P3 DOM 瘦身：首页全 DOM < 15,500（P12 后；P1-B 18,073）", d.all < 15500 && d.cards >= 580, `DOM=${d.all}, cards=${d.cards}, cardNodes=${d.cardNodes}`);
check("P3 卡片无内联 SVG；只剩页面装饰/控制图标 SVG < 100", d.cardSvg === 0 && d.svg < 100, `cardSvg=${d.cardSvg}, allSvg=${d.svg}`);
check("P3 4 类 CSS mask 图标可见（14px/12px）、mask 生效（去重后 587 卡（P38 重建））", d.clockN >= 580 && d.venueN > 500 && d.pinN > 500 && d.copyN > 500 && d.clock && d.clock.w === 14 && d.clock.h === 14 && d.copy && d.copy.w === 12 && d.clockMask.indexOf('data:image/svg+xml') >= 0 && d.clockBg !== 'rgba(0, 0, 0, 0)', JSON.stringify({clockN: d.clockN, venueN: d.venueN, pinN: d.pinN, copyN: d.copyN, clock: d.clock, copy: d.copy, mask: d.clockMask}));
check("P3 单文件：无 img、无外链 script/stylesheet、无横向溢出", d.imgs === 0 && d.extResources.length === 0 && d.docW <= d.innerW + 1, `img=${d.imgs}, ext=${JSON.stringify(d.extResources)}, docW=${d.docW}/${d.innerW}`);
await go(390, 844, true, "?lang=ar");
const ar = await ev("({all:document.querySelectorAll('*').length,cardSvg:document.querySelectorAll('#list .card svg').length,docW:document.documentElement.scrollWidth,innerW:innerWidth,clock:Math.round(document.querySelector('.ico-clock').getBoundingClientRect().height)})");
    check("P3 390 ar RTL：DOM < 15,500、无卡片 SVG、无溢出、图标 14px", ar.all < 15500 && ar.cardSvg === 0 && ar.docW <= ar.innerW + 1 && ar.clock === 14, JSON.stringify(ar));
check("全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
