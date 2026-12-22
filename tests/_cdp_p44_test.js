// P44 CDP: mobile shortcuts & floating expense card (entrance, modal, confirm, guide, deep link, dark, RTL, 390)
// Local server 8765 + Chrome 9222. Real DOM interaction, no stubs.
import fs from "node:fs";
import { connect } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const U44 = JSON.parse(fs.readFileSync("data/p44_ui_i18n.json", "utf8")).strings;
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; console.log("FAIL", name, extra); } };
const c = await connect();
const BASE = "http://127.0.0.1:8765/index.html";
const errs0 = c.errs.length;

const SEED = { v: 1, active: "t1", trips: [{ id: "t1", title: "P44 测试行程", created: "2026-12-22", budget: 1200,
  expenses: [
    { id: "e1", amt: 1000, cat: "stay", note: "两晚住宿", d: "2026-12-22", at: 1797891739001 },
    { id: "e2", amt: 250.5, cat: "food", note: "咖啡馆午餐", d: "2026-12-22", at: 1797891739002 }
  ],
  days: { "2026-12-22": { city: "Минск", lodging: "", notes: "", items: [] } } }] };
const seedJs = (float, pwa) => "localStorage.setItem('be_trips_v1', " + JSON.stringify(JSON.stringify(SEED)) + ");" +
  " localStorage." + (float ? "setItem" : "removeItem") + "('be_p44_float_v1'" + (float ? ",'1'" : "") + ");" +
  " localStorage." + (pwa ? "setItem" : "removeItem") + "('be_p44_pwa_v1'" + (pwa ? ",'1'" : "") + "); true";

async function load(lang = "zh", extra = "") {
  await c.nav(`${BASE}?lang=${lang}&nostats=1&p44t=${Date.now()}${extra}`);
  await c.waitReady(); await sleep(380);
}
async function tap(id) { await c.ev(`(function(){var b=document.getElementById('${id}'); if(b)b.click(); return true;})()`); await sleep(260); }
async function openBudget() { await tap("tabTripBtn"); await tap("tripBudgetTab"); await sleep(260); }
async function pressEscape() {
  const base = { key: "Escape", code: "Escape", windowsVirtualKeyCode: 27, nativeVirtualKeyCode: 27 };
  await c.send("Input.dispatchKeyEvent", Object.assign({ type: "keyDown" }, base));
  await c.send("Input.dispatchKeyEvent", Object.assign({ type: "keyUp" }, base));
}

async function state() {
  return await c.ev(`(function(){
    var q=function(s){return document.querySelector(s);};
    var f=document.getElementById('p44Float'), m=document.getElementById('p44Modal'), cf=document.getElementById('p44Confirm'), e=document.getElementById('p44Entry');
    var r=function(el){ if(!el) return null; var b=el.getBoundingClientRect(); return {t:Math.round(b.top),b:Math.round(b.bottom),l:Math.round(b.left),r:Math.round(b.right),w:Math.round(b.width),h:Math.round(b.height)}; };
    var lr=function(){try{return JSON.parse(localStorage.getItem('be_trips_v1'))||{};}catch(x){return {};}};
    var tp=(lr().trips||[]).filter(function(x){return x.id==='t1';})[0]||{};
    return {floatHidden:f?f.hidden:null, floatDisp:f?getComputedStyle(f).display:'', float:r(f),
      modalHidden:m?m.hidden:null, modal:r(m), confirmHidden:cf?cf.hidden:null, confirm:r(cf),
      entry:e?r(e):null, entryDisp:e?getComputedStyle(e).display:'', entryOn:e?e.classList.contains('on'):false,
      entryBtnText:document.getElementById('p44EntryBtn')?document.getElementById('p44EntryBtn').textContent:'',
      body:document.body.className,
      fTotal:document.getElementById('p44fTotal')?document.getElementById('p44fTotal').textContent:'',
      fState:document.getElementById('p44fState')?document.getElementById('p44fState').textContent:'',
      fKicker:document.getElementById('p44fKicker')?document.getElementById('p44fKicker').textContent:'',
      fAdd:document.getElementById('p44fAddTxt')?document.getElementById('p44fAddTxt').textContent:'',
      floatOn:localStorage.getItem('be_p44_float_v1'), pwaOn:localStorage.getItem('be_p44_pwa_v1'),
      sw:document.getElementById('p44FloatToggle')?document.getElementById('p44FloatToggle').getAttribute('aria-checked'):null,
      homeBtn:document.getElementById('p44HomeBtn')?document.getElementById('p44HomeBtn').textContent:'',
      guideHidden:document.getElementById('p44Guide')?document.getElementById('p44Guide').hidden:null,
      undoHidden:document.getElementById('p44Undo')?document.getElementById('p44Undo').hidden:null,
      undoText:document.getElementById('p44Undo')?document.getElementById('p44Undo').textContent:'',
      ctitle:document.getElementById('p44CTitle')?document.getElementById('p44CTitle').textContent:'',
      ctext:document.getElementById('p44CText')?document.getElementById('p44CText').textContent:'',
      ckeep:document.getElementById('p44CKeep')?document.getElementById('p44CKeep').textContent:'',
      cyes:document.getElementById('p44CYes')?document.getElementById('p44CYes').textContent:'',
      dialog:r(document.getElementById('p44Dialog')), confirmDialog:r(document.getElementById('p44ConfirmDialog')),
      toast:(document.getElementById('toast')||{}).textContent||'',
      active:document.activeElement?document.activeElement.id:'', scrollY:Math.round(scrollY),
      tab:document.documentElement.getAttribute('data-tab'), budgetHidden:document.getElementById('tripBudget')?document.getElementById('tripBudget').hidden:null,
      planHidden:document.getElementById('tripPlan')?document.getElementById('tripPlan').hidden:null,
      activeSub:document.getElementById('tripBudgetTab')?document.getElementById('tripBudgetTab').getAttribute('aria-selected'):'',
      search:location.search, docW:document.documentElement.scrollWidth, iw:window.innerWidth,
      toTop:(function(){var t=document.getElementById('toTop'); if(!t)return null; var b=t.getBoundingClientRect(); return {t:Math.round(b.top),b:Math.round(b.bottom),disp:getComputedStyle(t).display};})(),
      fBg:f?getComputedStyle(f).backgroundImage:'', fColor:f?getComputedStyle(f).color:'',
      fLine:r(q('#p44Float .p44-float-line')), fStateR:r(document.getElementById('p44fState')),
      entryBg:e?getComputedStyle(e).backgroundImage:'', entryTitle:q('#p44Entry b')?q('#p44Entry b').textContent:'',
      entryDesc:q('#p44Entry small')?q('#p44Entry small').textContent:'',
      modalTitle:document.getElementById('p44Dialog')?q('#p44Dialog h2')?q('#p44Dialog h2').textContent:'':''
    };
  })()`);
}

try {
  // ---------- 0) manifest shortcut ----------
  const mf = await (await fetch("http://127.0.0.1:8765/manifest.webmanifest")).json();
  check("manifest 含 1 条花销记账快捷方式", mf.shortcuts && mf.shortcuts.length === 1 && mf.shortcuts[0].url === "./?p44=budget" && mf.theme_color === "#FBFAF7", JSON.stringify(mf.shortcuts && mf.shortcuts[0]));

  // ---------- 1) mobile 390: entry -> modal -> toggle -> float ----------
  await c.viewport(390, 844, true); await c.media("light");
  await load("zh"); await c.ev(seedJs(false, false));
  await load("zh", "&m=1"); await openBudget();
  let s = await state();
  check("390：预算页显示「手机快捷入口」卡片，初始未启用、无浮卡", s.entry && s.entry.h >= 56 && s.entry.w > 300 && s.entryBtnText === U44.zh.p44EntryBtn && s.floatHidden === true && s.entryOn === false && s.entryTitle === U44.zh.p44EntryTitle, JSON.stringify({entry:s.entry,btn:s.entryBtnText,title:s.entryTitle}));
  await c.ev("window.scrollTo(0,0); true"); await sleep(120);
  await c.shot(OUT + "/p44_cdp_390_entry.png");

  await tap("p44EntryBtn");
  s = await state();
  check("390：入口打开底部弹窗（含开关/主屏/说明），焦点进弹窗，锁滚动", s.modalHidden === false && s.dialog && s.dialog.t > 350 && s.dialog.h < 700 && s.sw === "false" && s.guideHidden === true && s.undoHidden === true && s.active === "p44Dialog" && /p44-lock/.test(s.body), JSON.stringify({dialog:s.dialog,sw:s.sw,active:s.active,body:s.body}));
  const dialogText = await c.ev("document.getElementById('p44Dialog').innerText.replace(/\\s+/g,' ').trim()");
  check("弹窗标题/引导/两个选项/说明齐全", dialogText.indexOf(U44.zh.p44EntryTitle) >= 0 && dialogText.indexOf(U44.zh.p44FloatTitle) >= 0 && dialogText.indexOf(U44.zh.p44HomeTitle) >= 0 && dialogText.indexOf(U44.zh.p44ScopeNote) >= 0, dialogText.slice(0, 120));
  await c.shot(OUT + "/p44_cdp_390_modal_off.png");

  await tap("p44FloatToggle"); await sleep(150);
  s = await state();
  check("开启悬浮卡：开关 true、存储=1、toast、解锁关闭后可见", s.sw === "true" && s.floatOn === "1" && s.toast === U44.zh.p44FloatOnToast && s.floatHidden === false && s.float && s.float.h <= 72 && s.float.w > 340, JSON.stringify({sw:s.sw,on:s.floatOn,toast:s.toast,float:s.float}));
  await c.shot(OUT + "/p44_cdp_390_modal_on.png");

  await tap("p44Close"); await sleep(150);
  s = await state();
  check("关闭弹窗后浮卡常驻预算页：金额/状态/按钮正确、无 p44-lock", s.modalHidden === true && s.floatDisp === "flex" && s.floatHidden === false && s.fTotal === "1,250.50 BYN" && s.fState.indexOf("50.50 BYN") >= 0 && s.fAdd === U44.zh.p44FloatOpen && !/p44-lock/.test(s.body) && /p44-float-on/.test(s.body), JSON.stringify({float:s.float,total:s.fTotal,state:s.fState,body:s.body}));
  await c.shot(OUT + "/p44_cdp_390_float_budget.png");

  // ---------- 2) add -> focus, to-top no overlap ----------
  await tap("p44FloatAdd"); await sleep(900);
  s = await state();
  check("点「记一笔」：滚到预算并聚焦金额输入，浮卡仍在", s.scrollY > 120 && s.active === "budAmount" && s.floatHidden === false && s.floatDisp === "flex", JSON.stringify({scrollY:s.scrollY,active:s.active,float:s.float}));
  await c.shot(OUT + "/p44_cdp_390_float_add.png");

  await c.ev("window.scrollTo(0, document.documentElement.scrollHeight); true"); await sleep(450);
  s = await state();
  check("滚到底：回到顶部按钮在浮卡上方，不重叠", s.toTop && s.toTop.disp !== "none" && s.toTop.b <= s.float.t + 1 && s.float.b <= 844 + 1, JSON.stringify({toTop:s.toTop,float:s.float}));
  await c.shot(OUT + "/p44_cdp_390_bottom.png");

  // ---------- 3) × -> confirm -> keep -> confirm -> undo float ----------
  await c.ev("window.scrollTo(0,0); true"); await sleep(250);
  await tap("p44FloatX"); await sleep(200);
  s = await state();
  check("× 打开二次确认：标题/说明/保留/确定撤销，默认焦点在保留", s.confirmHidden === false && s.ctitle === U44.zh.p44UndoTitle && s.ctext === U44.zh.p44UndoText && s.ckeep === U44.zh.p44Keep && s.cyes === U44.zh.p44UndoYes && s.active === "p44CKeep", JSON.stringify({title:s.ctitle,active:s.active}));
  await c.shot(OUT + "/p44_cdp_390_confirm_float.png");
  await tap("p44CKeep"); await sleep(180);
  s = await state();
  check("保留：确认关闭、浮卡仍在、存储仍为 1", s.confirmHidden === true && s.floatHidden === false && s.floatOn === "1", JSON.stringify({floatHidden:s.floatHidden,on:s.floatOn}));
  await tap("p44FloatX"); await sleep(200); await tap("p44CYes"); await sleep(250);
  s = await state();
  check("确定撤销：浮卡移除、存储清空、toast 提示、入口失去启用态", s.floatHidden === true && s.floatOn === null && s.toast === U44.zh.p44FloatOffToast && s.entryOn === false && !/p44-float-on/.test(s.body), JSON.stringify({hidden:s.floatHidden,on:s.floatOn,toast:s.toast,entryOn:s.entryOn}));
  await c.shot(OUT + "/p44_cdp_390_float_removed.png");

  // ---------- 4) guide path + pwa + all-undo 2-step ----------
  await tap("p44EntryBtn"); await tap("p44FloatToggle"); await sleep(200);
  await c.ev("(function(){p44.installPrompt=null; return true;})()");
  await tap("p44HomeBtn"); await sleep(300);
  s = await state();
  check("主屏引导：p44.installPrompt 为空时展示手动步骤，URL 带直达参数", s.guideHidden === false && /[?&]p44=budget/.test(s.search) && /[?&]lang=zh/.test(s.search) && s.floatOn === "1", JSON.stringify({guideHidden:s.guideHidden,search:s.search}));
  const gtext = await c.ev("document.getElementById('p44Guide').innerText.replace(/\\s+/g,' ').trim()");
  check("引导含复制直达链接/我已完成添加与浏览器步骤", gtext.indexOf(U44.zh.p44CopyLink) >= 0 && gtext.indexOf(U44.zh.p44HomeDone) >= 0 && gtext.indexOf("iPhone") >= 0, gtext.slice(0, 120));
  await c.shot(OUT + "/p44_cdp_390_guide.png");
  await tap("p44GuideDone"); await sleep(220);
  s = await state();
  check("完成添加：pwa=1、按钮已添加、undo 显示、guide 收起、toast", s.pwaOn === "1" && s.homeBtn === U44.zh.p44HomeAdded && s.undoHidden === false && s.guideHidden === true && s.toast === U44.zh.p44HomeAddedToast && s.floatOn === "1", JSON.stringify({pwa:s.pwaOn,btn:s.homeBtn,undo:s.undoHidden,toast:s.toast}));
  await tap("p44Undo"); await sleep(220);
  s = await state();
  check("撤销添加（含主屏）用专门文案，保留/确定撤销", s.confirmHidden === false && s.ctext === U44.zh.p44UndoPwaText && s.active === "p44CKeep", JSON.stringify({ctext:s.ctext}));
  await tap("p44CKeep"); await sleep(180);
  s = await state();
  check("保留（主屏）：pwa 与 float 均不变", s.pwaOn === "1" && s.floatOn === "1" && s.confirmHidden === true, JSON.stringify({pwa:s.pwaOn,float:s.floatOn}));
  await tap("p44Undo"); await sleep(220); await tap("p44CYes"); await sleep(250);
  s = await state();
  check("确定撤销全部：modal 关闭、浮卡移除、pwa 清空、toast 专用文案、入口失去启用态", s.floatHidden === true && s.floatOn === null && s.pwaOn === null && s.modalHidden === true && s.toast === U44.zh.p44UndoPwaToast && s.entryOn === false, JSON.stringify({float:s.floatOn,pwa:s.pwaOn,toast:s.toast,modal:s.modalHidden}));
  await c.ev("window.scrollTo(0,0); true"); await sleep(150);
  await c.shot(OUT + "/p44_cdp_390_undo_all.png");

  // ---------- 5) Escape + focus restore; deep link ----------
  await tap("p44EntryBtn"); await sleep(120); await pressEscape(); await sleep(180);
  s = await state();
  check("Escape 关弹窗并回到入口按钮焦点", s.modalHidden === true && s.active === "p44EntryBtn" && !/p44-lock/.test(s.body), JSON.stringify({hidden:s.modalHidden,active:s.active,body:s.body}));

  await load("zh"); await c.ev(seedJs(true, false));    // 直接 seed float on，测深链
  await load("zh", "&p44=budget"); await sleep(650);
  s = await state();
  check("深链 ?p44=budget：进我的行程→花销记账，浮卡可见，无横溢", s.tab === "trip" && s.budgetHidden === false && s.activeSub === "true" && s.floatHidden === false && s.docW <= 391, JSON.stringify({tab:s.tab,budget:s.budgetHidden,activeSub:s.activeSub,floatHidden:s.floatHidden,docW:s.docW}));
  await c.shot(OUT + "/p44_cdp_390_deeplink.png");

  // ---------- 6) home page float ----------
  await load("zh", "&m=2");
  s = await state();
  check("活动页：浮卡常驻底部、entry 不在活动页、文案与金额正确", s.tab === "events" && s.floatHidden === false && s.float.w > 340 && s.entry === null && s.fKicker === U44.zh.p44FloatKicker && s.fTotal === "1,250.50 BYN" && s.docW <= 391, JSON.stringify({float:s.float,entry:s.entry,kicker:s.fKicker}));
  await c.shot(OUT + "/p44_cdp_390_home_float.png");
  await c.ev("window.scrollTo(0, document.documentElement.scrollHeight); true"); await sleep(350);

  // ---------- 7) dark ----------
  await c.media("dark"); await load("zh", "&p44=budget&dark=1"); await sleep(600);
  s = await state();
  check("深色：浮卡深蓝渐变/白字；入口深色；无横溢", (s.fBg || "").indexOf("rgb(22, 37, 83)") >= 0 && s.fColor === "rgb(255, 255, 255)" && (s.entryBg || "").indexOf("rgb(30, 42, 71)") >= 0 && s.docW <= 391, JSON.stringify({fBg:(s.fBg || "").slice(0, 70),entryBg:(s.entryBg || "").slice(0, 70),docW:s.docW}));
  await c.shot(OUT + "/p44_cdp_390_dark.png");

  // ---------- 8) EN / AR ----------
  await c.media("light"); await load("en", "&p44=budget"); await sleep(600);
  s = await state();
  check("英文：入口/浮卡全本地化（无中文）", s.entryTitle === U44.en.p44EntryTitle && s.fKicker === U44.en.p44FloatKicker && s.fAdd === U44.en.p44FloatOpen && s.entryBtnText === U44.en.p44EntryBtn && !/[\u3400-\u9fff]/.test(s.entryTitle + s.fKicker + s.fAdd), JSON.stringify({title:s.entryTitle,kicker:s.fKicker,add:s.fAdd}));
  await c.shot(OUT + "/p44_cdp_390_en.png");

  await load("ar", "&p44=budget"); await sleep(600);
  s = await state();
  const arLine = await c.ev("(function(){var l=document.querySelector('#p44Float .p44-float-line'),r=l.getBoundingClientRect(),st=document.getElementById('p44fState').getBoundingClientRect(); return {wrap:getComputedStyle(l).flexWrap,lh:Math.round(r.height),sh:Math.round(st.height),sr:Math.round(st.right),lr:Math.round(r.right),fw:Math.round(r.width),docW:document.documentElement.scrollWidth};})()");
  check("阿拉伯语 RTL：浮卡状态换行不截断、不溢出视口", s.floatHidden === false && arLine.wrap === "wrap" && arLine.sh > 14 && arLine.sr <= arLine.lr + 1 && s.float.h >= 80 && arLine.docW <= 391, JSON.stringify({s:s.float,arLine}));
  await c.shot(OUT + "/p44_cdp_390_ar.png");

  // ---------- 9) desktop ----------
  await c.viewport(1280, 1000, false); await c.media("light");
  await load("zh"); await c.ev(seedJs(true, false));
  await load("zh", "&d=1");
  await tap("tabTripBtn"); await tap("tripBudgetTab"); await sleep(300);
  s = await state();
  check("桌面 1280：入口/浮卡均不显示，预算页正常", s.entryDisp === "none" && s.floatDisp === "none" && s.floatHidden === true && (!s.entry || s.entry.w === 0), JSON.stringify({entryDisp:s.entryDisp,floatDisp:s.floatDisp,entry:s.entry}));
  await c.shot(OUT + "/p44_cdp_1280_desktop.png");

  // cleanup localStorage for following suites
  await c.ev("localStorage.removeItem('be_p44_float_v1'); localStorage.removeItem('be_p44_pwa_v1'); localStorage.removeItem('be_trips_v1'); true");
  check("无 JS 运行时错误", c.errs.length === errs0, JSON.stringify(c.errs.slice(errs0, errs0 + 3)));
} finally { try { c.ws.close(); } catch {} }
console.log(`checks: ${pass}/${pass + fail}`);
process.exit(fail ? 1 : 0);
