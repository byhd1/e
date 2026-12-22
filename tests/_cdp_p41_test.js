// P41 CDP: 深色/浅色下「行程安排 / 花销记账」切换按钮清晰度 + 交通分类
// Local server 8765 + Chrome 9222. Real DOM / real seeded localStorage.
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const UI = JSON.parse(fs.readFileSync("data/p39_ui_i18n.json", "utf8")).strings;
let pass = 0, fail = 0;
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; console.log("FAIL", name, extra); } };
const c = await connect();
const BASE = "http://127.0.0.1:8765/index.html";
const SEED = {
  v: 1, active: "t1", trips: [{
    id: "t1", title: "P41 测试行程", created: "2026-12-22", budget: 1200,
    expenses: [
      { id: "e1", amt: 1000, cat: "stay", note: "两晚住宿", d: "2026-12-22", at: 1797891739001 },
      { id: "e2", amt: 250.5, cat: "food", note: "咖啡馆午餐", d: "2026-12-22", at: 1797891739002 }
    ],
    days: { "2026-12-22": { city: "Минск", lodging: "", notes: "", items: [] } }
  }]
};
let errs0 = c.errs.length;

// Move to local origin before seeding (browser may have been left on the live site).
await c.nav(BASE + "?lang=zh&nostats=1&p41seed=" + Date.now());
await c.waitReady(); await sleep(300);
await c.ev("localStorage.setItem('be_trips_v1', " + JSON.stringify(JSON.stringify(SEED)) + "); localStorage.removeItem('p12lang'); true");

async function load(lang, extra = "") {
  await c.nav(`${BASE}?lang=${lang}&nostats=1&p41t=${Date.now()}${extra}`);
  await c.waitReady(); await sleep(380);
  await c.ev("(function(){var b=document.getElementById('tabTripBtn'); if(b)b.click(); return true;})()");
  await sleep(280);
}
async function openBudget() {
  await c.ev("(function(){var b=document.getElementById('tripBudgetTab'); if(b)b.click(); return true;})()");
  await sleep(360);
}
async function state() {
  return await c.ev(`(function(){
    var g=function(x){var r=x.getBoundingClientRect();return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)}};
    var pl=document.getElementById('tripPlanTab'), bt=document.getElementById('tripBudgetTab'), nav=document.getElementById('tripSubnav');
    var S=function(x,pse){var s=getComputedStyle(x,pse||null);return {bg:s.backgroundColor,color:s.color,border:s.borderTopColor,bw:s.borderTopWidth,shadow:s.boxShadow,font:s.fontSize,weight:s.fontWeight,mask:(s.maskImage||s.webkitMaskImage||''),content:(s.content||'')}};
    var hidden=function(x){return !x || x.hidden || !(x.offsetWidth||x.offsetHeight||x.getClientRects().length)};
    var cats={}; Array.from(document.querySelectorAll('#tripBudget .bud-cat')).forEach(function(x){cats[x.getAttribute('data-pcat')]=(x.innerText||'').replace(/\\s+/g,' ').trim();});
    var pick=Array.from(document.querySelectorAll('#budCatPicks [data-bcat]')).map(function(x){return (x.innerText||'').trim();});
    var b=document.getElementById('tripBudget');
    return {w:innerWidth, docW:document.documentElement.scrollWidth, dark:matchMedia('(prefers-color-scheme: dark)').matches,
      nav:g(nav), plan:g(pl), budget:g(bt), navHidden:hidden(nav), budgetShown:!hidden(b),
      planTxt:(pl.innerText||'').replace(/\\s+/g,' ').trim(), budgetTxt:(bt.innerText||'').replace(/\\s+/g,' ').trim(),
      planSel:pl.getAttribute('aria-selected'), budgetSel:bt.getAttribute('aria-selected'),
      planSt:S(pl), budgetSt:S(bt), planIco:S(pl,'::before'), budgetIco:S(bt,'::before'),
      cats:cats, picks:pick, hi:[...document.querySelectorAll('#tripBudget *')].some(function(x){return (x.childElementCount===0)&&((x.textContent||'').trim()==='出行');}),
      bodyBg:getComputedStyle(document.body).backgroundColor,
      pickerShown:!!(document.getElementById('tripPicker') && document.getElementById('tripPicker').getClientRects().length),
      total:(document.querySelector('#tripBudget .bud-total b i')||{}).textContent||''
    };
  })()`);
}
function rgb(s) { const m = /rgba?\(([^)]+)\)/.exec(s || ""); if (!m) return null; return m[1].split(",").slice(0, 3).map(x => parseFloat(x)); }
function lum(a) { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(a[0]) + 0.7152 * f(a[1]) + 0.0722 * f(a[2]); }
function ratio(a, b) { const x = lum(rgb(a)), y = lum(rgb(b)); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
function diff(a, b) { return a && b && (Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2])); }

try {
  // ---------- 1) 1280 dark: active budget, then click 行程安排 ----------
  await c.viewport(1280, 1000, false);
  await c.media("dark");
  await load("zh");
  await openBudget();
  let s = await state();
  const act = s.budgetSt, ina = s.planSt;
  check("1280 深色：两个切换按钮都可见、48px 高、有独立图标（不再是隐形文字）",
    !s.navHidden && s.plan.w >= 100 && s.budget.w >= 180 && s.plan.h >= 44 && s.budget.h >= 44 &&
    /url\(/.test(s.planIco.mask) && /url\(/.test(s.budgetIco.mask) && s.planIco.content !== "none" && s.budgetIco.content !== "none",
    JSON.stringify({plan:s.plan,budget:s.budget,ico:s.planIco.mask.slice(0,20)}));
  check("1280 深色：选中「花销记账」为亮蓝底白字，未选中「行程安排」为有边框深色按钮（不是隐形灰字）",
    s.budgetSel === "true" && s.planSel === "false" && act.bg === "rgb(84, 106, 224)" && act.color === "rgb(255, 255, 255)" &&
    diff(rgb(act.bg), rgb(ina.bg)) >= 150 && ina.bg === "rgb(29, 38, 54)" && ina.color === "rgb(243, 246, 251)" && ina.bw === "1px" &&
    ratio(ina.color, ina.bg) >= 10 && ratio(act.color, act.bg) >= 4.5,
    JSON.stringify({act:act.bg,inactive:ina.bg,contrastAct:ratio(act.color,act.bg).toFixed(2),contrastIna:ratio(ina.color,ina.bg).toFixed(2)}));
  check("1280 深色：按钮文字是 行程安排 / 花销记账 + 1,250.50 BYN 徽标；预算视图已打开",
    s.planTxt === UI.zh.tripBudgetPlan && s.budgetTxt.indexOf(UI.zh.tripBudgetTab) === 0 && s.budgetTxt.indexOf("1,250.50 BYN") > 0 && s.budgetShown && s.total === "1,250.50");
  check("1280 深色：分类 tile 与记账 chips 均为「交通」，不再出现「出行」",
    s.cats.transport === "交通 0.00 BYN" && s.picks.includes("交通") && !s.picks.includes("出行") && !s.hi && !JSON.stringify(s.cats).includes("出行"),
    JSON.stringify({tile:s.cats.transport,chips:s.picks}));
  await c.ev("window.scrollTo(0,0); true"); await sleep(180);
  await c.shot(OUT + "/p41_cdp_dark_1280_budget.png");

  await c.ev("(function(){var b=document.getElementById('tripPlanTab'); if(b)b.click(); return true;})()");
  await sleep(360);
  s = await state();
  check("1280 深色：点已清晰描边的「行程安排」→ 回到行程安排，预算隐藏、选中态翻转（亮蓝）",
    s.planSel === "true" && s.budgetSel === "false" && !s.budgetShown && s.planSt.bg === "rgb(84, 106, 224)" && s.budgetSt.bg === "rgb(29, 38, 54)",
    JSON.stringify({planSel:s.planSel, budgetShown:s.budgetShown, planBg:s.planSt.bg, budgetBg:s.budgetSt.bg}));
  await c.shot(OUT + "/p41_cdp_dark_1280_plan.png");

  // keyboard arrow back to budget
  await c.ev("(function(){var b=document.getElementById('tripPlanTab'); b.focus(); return true;})()");
  await c.send("Input.dispatchKeyEvent", { type: "keyDown", key: "ArrowRight", code: "ArrowRight", windowsVirtualKeyCode: 39, nativeVirtualKeyCode: 39 });
  await c.send("Input.dispatchKeyEvent", { type: "keyUp", key: "ArrowRight", code: "ArrowRight", windowsVirtualKeyCode: 39, nativeVirtualKeyCode: 39 });
  await sleep(380);
  s = await state();
  check("键盘 → 方向键：聚焦「行程安排」按 ArrowRight 切回花销记账（aria-selected 同步）", s.budgetSel === "true" && s.budgetShown && s.planSel === "false", JSON.stringify({p:s.planSel,b:s.budgetSel,shown:s.budgetShown}));

  // ---------- 2) 390 dark: user's exact scenario ----------
  await c.viewport(390, 844, true);
  await c.media("dark");
  await load("zh");
  await openBudget();
  s = await state();
  check("390 深色：子导航占满宽度（362），两按钮等宽（各 177×48），无横溢",
    s.docW <= 391 && s.nav.w >= 350 && s.nav.w <= 364 && Math.abs(s.plan.w - s.budget.w) <= 1 && Math.abs(s.plan.w - 177) <= 2 && s.plan.h === 48 && s.budget.h === 48,
    JSON.stringify({nav:s.nav,plan:s.plan,budget:s.budget,docW:s.docW}));
  check("390 深色：选中「花销记账」亮蓝、未选中「行程安排」深色底+浅字（对比度达标）",
    s.budgetSt.bg === "rgb(84, 106, 224)" && s.planSt.bg === "rgb(29, 38, 54)" && ratio(s.planSt.color, s.planSt.bg) >= 10 && ratio(s.budgetSt.color, s.budgetSt.bg) >= 4.5,
    JSON.stringify({planBg:s.planSt.bg,actBg:s.budgetSt.bg}));
  check("390 深色：带金额徽标仍完整显示（1,250.50 BYN 未截断）",
    s.budgetTxt.indexOf("花销记账") === 0 && s.budgetTxt.indexOf("1,250.50 BYN") > 0 && s.budget.w === 177);
  await c.shot(OUT + "/p41_cdp_dark_390_budget.png");
  await c.ev("(function(){var b=document.getElementById('tripPlanTab'); if(b)b.click(); return true;})()");
  await sleep(380);
  s = await state();
  check("390 深色：点「行程安排」能切回，且行程选择/工具卡/搜索框可见（用户场景）",
    s.planSel === "true" && s.budgetSel === "false" && !s.budgetShown && s.pickerShown && s.planSt.bg === "rgb(84, 106, 224)" && s.budgetSt.bg === "rgb(29, 38, 54)" && s.docW <= 391,
    JSON.stringify({planSel:s.planSel,budgetShown:s.budgetShown,pickerShown:s.pickerShown,docW:s.docW}));
  await c.shot(OUT + "/p41_cdp_dark_390_plan.png");
  // budget button still one tap away from plan view
  await c.ev("(function(){var b=document.getElementById('tripBudgetTab'); if(b)b.click(); return true;})()");
  await sleep(360);
  s = await state();
  check("390 深色：行程安排 → 再次点「花销记账」正常返回预算", s.budgetShown && s.budgetSel === "true" && s.total === "1,250.50");

  // ---------- 3) 1280 light: same chip-like button style, active blue ----------
  await c.viewport(1280, 1000, false);
  await c.media("light");
  await load("zh");
  await openBudget();
  s = await state();
  check("1280 浅色：白底描边未选中 / 蓝底白字选中，切换一眼可辨",
    s.planSt.bg === "rgb(255, 255, 255)" && s.planSt.color === "rgb(32, 41, 49)" && s.planSt.bw === "1px" && s.budgetSt.bg === "rgb(76, 99, 210)" && s.budgetSt.color === "rgb(255, 255, 255)" && ratio(s.budgetSt.color, s.budgetSt.bg) >= 5,
    JSON.stringify({plan:s.planSt.bg,act:s.budgetSt.bg,contrast:ratio(s.budgetSt.color,s.budgetSt.bg).toFixed(2)}));
  check("1280 浅色：图标、按钮高度（44）与「交通」分类保持", /url\(/.test(s.planIco.mask) && s.plan.h === 44 && s.cats.transport === "交通 0.00 BYN");
  await c.shot(OUT + "/p41_cdp_light_1280_budget.png");

  // ---------- 4) EN / DE 390 ----------
  await c.viewport(390, 844, true);
  await c.media("light");
  await load("en");
  await openBudget();
  s = await state();
  check("390 英语：Itinerary / Budget & expenses + Transport，无横溢",
    s.planTxt === UI.en.tripBudgetPlan && s.budgetTxt.indexOf(UI.en.tripBudgetTab) === 0 && s.cats.transport === "Transport 0.00 BYN" && s.docW <= 391,
    JSON.stringify({plan:s.planTxt,budget:s.budgetTxt,transport:s.cats.transport}));
  await c.shot(OUT + "/p41_cdp_en_390_budget.png");
  await c.viewport(1280, 1000, false);
  await load("de");
  await openBudget();
  s = await state();
  check("1280 德语：Reiseplan / Budget & Ausgaben + Transport，本地化不回退",
    s.planTxt === UI.de.tripBudgetPlan && s.budgetTxt.indexOf(UI.de.tripBudgetTab) === 0 && s.cats.transport === "Transport 0.00 BYN" && s.planSt.bg === "rgb(255, 255, 255)",
    JSON.stringify({plan:s.planTxt,budget:s.budgetTxt,transport:s.cats.transport}));

  check("无 JS 运行时错误", c.errs.length === errs0, JSON.stringify(c.errs.slice(errs0)));
} finally {
  console.log(`checks: ${pass}/${pass + fail}`);
  try { c.ws.close(); } catch (e) {}
  process.exit(fail ? 1 : 0);
}
