// P37 CDP: "地图选住宿" stay address picker on the public site (My Trip).
// Uses local server 8765 + Chrome 9222; real Nominatim query once, then deterministic fetch stubs.
import fs from "node:fs";
import { connect } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const P37_FILE = JSON.parse(fs.readFileSync("data/p37_ui_i18n.json", "utf8"));
const p37 = P37_FILE.strings;
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; console.log("FAIL", name, extra); } };
const c = await connect();
const URL0 = "http://127.0.0.1:8765/index.html?lang=";

async function waitFor(fn, timeout = 9000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) {
    try { if (await fn()) return true; } catch (e) {}
    await sleep(150);
  }
  return false;
}
async function tripView(lang = "zh") {
  await c.media("light");
  await c.nav(URL0 + lang + "&nostats=1&p37=" + Date.now());
  await c.waitReady(); await sleep(300);
  await c.ev("document.getElementById('tabTripBtn').click(); true");
  await sleep(350);
}
const OPEN = "document.querySelector('.trip-lodging-pick').click(); true";
const CLOSE = "document.getElementById('stayPickClose').click(); true";

try {
  await c.viewport(1280, 1000, false);
  await c.nav(URL0 + "zh&nostats=1&p37=" + Date.now());
  await c.waitReady(); await sleep(300);
  await c.ev(`(() => { localStorage.setItem("be_trips_v1", JSON.stringify({v:1, active:"t1", trips:[{id:"t1", title:"测试行程", created:"2026-12-22", days:{"2026-12-22":{city:"Минск", lodging:"", notes:"", items:[{id:"i1", eid:"", custom:1, t:"夜游明斯克", tm:"19:00", v:"", a:"", c:"Минск", u:"", cat:"other", ds:"", d:"2026-12-22", sd:"", ed:"", from:"", mode:"", line:"", note:"", booking:"", done:0}]}}}]})); return true; })()`);
  await tripView("zh");

  check("76 语种 × 9 条 P37 文案已注入运行时", Object.keys(p37).length === 76 && Object.keys(p37.zh).length === 9 && p37.ru.lodgingPickBtn === "Выбрать на карте", "");

  const btn = await c.ev(`(() => { const b=document.querySelector('.trip-lodging-pick'), i=document.querySelector('.trip-lodging'), r=document.querySelector('.trip-lodging-row'); if(!b||!i) return null; const rb=b.getBoundingClientRect(), ri=i.getBoundingClientRect(); return {n:document.querySelectorAll('.trip-lodging-pick').length, text:b.innerText.trim(), sameRow:!!r && r.contains(b) && r.contains(i), topDiff:Math.abs(rb.top-ri.top), gap:Math.round(rb.left-ri.right), bw:Math.round(rb.width), visible:rb.width>10}; })()`);
  check("住宿输入旁出现「地图选住宿」按钮", !!btn && btn.n === 1 && btn.text === "地图选住宿" && btn.visible, JSON.stringify(btn));
  check("按钮与住宿输入同一行且不重叠", !!btn && btn.sameRow && btn.topDiff < 8 && btn.gap >= 0, JSON.stringify(btn));
  await c.shot(OUT + "/p37_zh_trip_1280.png");

  await c.ev("document.querySelector('.trip-lodging-pick').focus(); " + OPEN);
  await sleep(450);
  const op = await c.ev(`(() => { const el=document.getElementById('stayPick'), inp=document.getElementById('stayPickInput'), a=document.getElementById('stayPickYandex'); return {hidden:el.hidden, title:document.getElementById('stayPickTitle').textContent, lead:document.getElementById('stayPickLead').textContent, ph:inp.placeholder, go:document.getElementById('stayPickGo').textContent, ylabel:document.getElementById('stayPickYandexLabel').textContent, href:a.href, target:a.target, rel:a.rel, focus:document.activeElement.id, overflow:document.body.style.overflow, role:el.querySelector('[role=dialog]').getAttribute('aria-modal')}; })()`);
  check("点击后打开选址弹层并聚焦搜索框", op.hidden === false && op.focus === "stayPickInput" && op.overflow === "hidden" && op.role === "true", JSON.stringify({hidden:op.hidden, focus:op.focus}));
  check("弹层中文标题/引导/占位/按钮文案正确", op.title === p37.zh.lodgingPickTitle && op.lead === p37.zh.lodgingPickLead && op.ph === p37.zh.lodgingPickPh && op.go === p37.zh.lodgingPickSearch, "");
  const yCityOk = decodeURIComponent(op.href).indexOf("Минск") >= 0 || op.href.indexOf("ll=27.5615%2C53.9023") >= 0;
  check("Yandex 地图链接带当天城市、新窗口打开", op.href.indexOf("https://yandex.by/maps/") === 0 && yCityOk && op.target === "_blank" && op.rel.indexOf("noopener") >= 0, op.href);
  check("Yandex 按钮文字本地化", op.ylabel === p37.zh.lodgingPickOpen, "");
  await c.shot(OUT + "/p37_zh_modal_empty_1280.png");

  await c.ev("(() => { const i=document.getElementById('stayPickInput'); i.value='гостиница'; i.dispatchEvent(new Event('input',{bubbles:true})); return true; })()");
  const got = await waitFor(async () => (await c.ev("document.querySelectorAll('.stay-result').length")) >= 4, 12000);
  const res = await c.ev(`(() => ({n:document.querySelectorAll('.stay-result').length, items:[...document.querySelectorAll('.stay-result')].slice(0,8).map(b=>({name:b.querySelector('b').textContent, addr:b.querySelector('small').textContent, title:b.title})), msg:document.getElementById('stayPickMsg').textContent, msgHidden:document.getElementById('stayPickMsg').hidden}))()`);
  check("搜索「гостиница」返回酒店结果（≥4）", got && res.n >= 4, JSON.stringify({n: res.n}));
  check("结果以当天的明斯克市为主（Nominatim 实时返回，允许少量邻近地区）", res.items.length >= 4 && res.items.filter(x => x.addr.indexOf("Минск") >= 0).length >= 4, JSON.stringify(res.items.slice(0, 2)));
  await c.shot(OUT + "/p37_zh_results_1280.png");

  const first = res.items[0];
  await c.ev("document.querySelector('.stay-result').click(); true");
  await sleep(500);
  const after = await c.ev(`(() => { const t=JSON.parse(localStorage.getItem('be_trips_v1')); return {hidden:document.getElementById('stayPick').hidden, val:document.querySelector('.trip-lodging').value, saved:t.trips[0].days['2026-12-22'].lodging, toast:document.getElementById('toast').textContent, overflow:document.body.style.overflow}; })()`);
  check("点击结果自动填入住宿地址并持久化", after.hidden && after.val === first.addr && after.saved === first.addr && after.val.length > 5, JSON.stringify(after));
  check("填入后显示本地化提示、解除滚动锁", after.toast === p37.zh.lodgingPickDone && after.overflow === "", "");
  await c.shot(OUT + "/p37_zh_filled_1280.png");

  // reopen: value prefilled + Yandex link follows the chosen value
  await c.ev("document.querySelector('.trip-lodging-pick').focus(); " + OPEN);
  await sleep(350);
  const re = await c.ev(`(() => ({val:document.getElementById('stayPickInput').value, href:document.getElementById('stayPickYandex').href}))()`);
  check("再次打开回填已选地址", re.val === first.addr, re.val);
  check("Yandex 链接随已选地址更新", decodeURIComponent(re.href).indexOf(first.addr) >= 0 && decodeURIComponent(re.href).indexOf("Минск") >= 0, re.href);

  // Escape closes + returns focus to trigger
  await c.ev("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); true");
  await sleep(250);
  const esc = await c.ev("({hidden:document.getElementById('stayPick').hidden, overflow:document.body.style.overflow, cls:(document.activeElement&&document.activeElement.className)||''})");
  check("Esc 关闭弹层、恢复滚动并回到触发按钮", esc.hidden && esc.overflow === "" && String(esc.cls).indexOf("trip-lodging-pick") >= 0, JSON.stringify(esc));

  // Deterministic no-result + fallback (stub fetch only for nominatim, keep all page functionality)
  await c.ev(`(() => { window.__origFetch = window.fetch; window.__calls = []; window.fetch = function(url, opt){ if(String(url).indexOf('nominatim.openstreetmap.org') >= 0){ window.__calls.push(String(url)); return Promise.resolve(new Response('[]',{status:200, headers:{'Content-Type':'application/json'}})); } return window.__origFetch.apply(this, arguments); }; return true; })()`);
  await c.ev(OPEN); await sleep(300);
  await c.ev("(() => { const i=document.getElementById('stayPickInput'); i.value='zzzz_no_such_place_qwerty'; i.dispatchEvent(new Event('input',{bubbles:true})); return true; })()");
  const nores = await waitFor(async () => (await c.ev("document.getElementById('stayPickMsg').hidden === false")), 5000);
  const nr = await c.ev("({calls:window.__calls, msg:document.getElementById('stayPickMsg').textContent, n:document.querySelectorAll('.stay-result').length, cls:document.getElementById('stayPickMsg').className})");
  check("无结果时给出本地化提示，且先有界、再全国兜底", nores && nr.msg === p37.zh.lodgingPickNone && nr.n === 0 && nr.calls.length === 2 && nr.calls[0].indexOf("bounded=1") >= 0 && nr.calls[1].indexOf("bounded=1") < 0, JSON.stringify({msg: nr.msg, calls: nr.calls.length}));

  // Deterministic error state
  await c.ev("(() => { window.fetch = function(url, opt){ if(String(url).indexOf('nominatim.openstreetmap.org') >= 0){ return Promise.resolve(new Response('',{status:503})); } return window.__origFetch.apply(this, arguments); }; return true; })()");
  await c.ev("(() => { const i=document.getElementById('stayPickInput'); i.value='отель'; i.dispatchEvent(new Event('input',{bubbles:true})); return true; })()");
  const errOk = await waitFor(async () => (await c.ev("document.getElementById('stayPickMsg').textContent")) === p37.zh.lodgingPickError, 5000);
  check("搜索失败时显示可重试的本地化错误", errOk, "");
  await c.ev(CLOSE); await sleep(250);
  await c.ev("window.fetch = window.__origFetch; true");

  // Manual typing still works (existing function preserved)
  await c.ev("(() => { const i=document.querySelector('.trip-lodging'); i.value='ул. Ленина 1, Минск'; i.dispatchEvent(new Event('input',{bubbles:true})); return true; })()");
  const manual = await c.ev("JSON.parse(localStorage.getItem('be_trips_v1')).trips[0].days['2026-12-22'].lodging");
  check("手动输入住宿地址仍正常保存", manual === "ул. Ленина 1, Минск", manual);

  // RU locale
  await tripView("ru");
  const ruBtn = await c.ev("document.querySelector('.trip-lodging-pick').innerText.trim()");
  await c.ev(OPEN); await sleep(300);
  const ru = await c.ev("({title:document.getElementById('stayPickTitle').textContent, ph:document.getElementById('stayPickInput').placeholder, go:document.getElementById('stayPickGo').textContent, ylabel:document.getElementById('stayPickYandexLabel').textContent, close:document.getElementById('stayPickClose').getAttribute('aria-label')})");
  check("RU 界面按钮/弹层文案本地化", ruBtn === p37.ru.lodgingPickBtn && ru.title === p37.ru.lodgingPickTitle && ru.ph === p37.ru.lodgingPickPh && ru.go === p37.ru.lodgingPickSearch && ru.ylabel === p37.ru.lodgingPickOpen, JSON.stringify(ru));
  await c.shot(OUT + "/p37_ru_modal_1280.png");
  await c.ev(CLOSE); await sleep(200);

  // Mobile 390 (zh)
  await c.viewport(390, 844, true);
  await tripView("zh");
  const mPre = await c.ev("({docW:document.documentElement.scrollWidth, iw:innerWidth, btn:document.querySelector('.trip-lodging-pick').innerText.trim(), rowW:Math.round(document.querySelector('.trip-lodging-row').getBoundingClientRect().width), tripW:Math.round(document.getElementById('tripSection').getBoundingClientRect().width)})");
  check("390 手机：按钮显示且页面无横向溢出", mPre.btn === "地图选住宿" && mPre.docW <= mPre.iw + 1, JSON.stringify(mPre));
  await c.ev(OPEN); await sleep(500);
  const mOpen = await c.ev("(() => { const d=document.querySelector('.stay-pick-dialog').getBoundingClientRect(), el=document.getElementById('stayPick'); return {hidden:el.hidden, dialW:Math.round(d.width), left:Math.round(d.left), right:Math.round(d.right), vw:innerWidth, docW:document.documentElement.scrollWidth, focus:document.activeElement.id, inputW:Math.round(document.getElementById('stayPickInput').getBoundingClientRect().width), goW:Math.round(document.getElementById('stayPickGo').getBoundingClientRect().width)}; })()");
  check("390 手机：选点弹层完整贴合屏幕", mOpen.hidden === false && mOpen.left >= 0 && mOpen.right <= 390 && mOpen.dialW >= 320 && mOpen.docW <= 391, JSON.stringify(mOpen));
  await c.shot(OUT + "/p37_zh_modal_390.png");
  await c.ev(CLOSE); await sleep(250);

  // Dark 1280
  await c.viewport(1280, 1000, false);
  await c.media("dark");
  await c.nav(URL0 + "zh&nostats=1&p37=" + Date.now()); await c.waitReady(); await sleep(300);
  await c.ev("document.getElementById('tabTripBtn').click(); true"); await sleep(300);
  await c.ev(OPEN); await sleep(450);
  const dark = await c.ev("(() => { const g=s=>getComputedStyle(document.querySelector(s)).backgroundColor; return {bg:g('.stay-pick-dialog'), input:g('#stayPickInput'), yandex:g('#stayPickYandex'), btn:g('#stayPickGo'), title:getComputedStyle(document.getElementById('stayPickTitle')).color, body:g('body')}; })()");
  check("深色模式：弹层/输入框/按钮使用深色表面", dark.bg !== "rgb(255, 255, 255)" && dark.input !== "rgb(255, 255, 255)" && dark.body === "rgb(15, 20, 28)", JSON.stringify(dark));
  await c.shot(OUT + "/p37_dark_modal_1280.png");
  await c.ev(CLOSE); await sleep(200);
  await c.media("light");

  check("全流程无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 3)));
} catch (e) {
  fail++;
  console.log("FAIL exception", e && e.stack || e);
}
console.log(`\nchecks: ${pass}/${pass + fail}`);
process.exit(fail ? 1 : 0);
