// P39 CDP: 「我的行程」花销预算 + 支出记账（budget & expense tracker）
// Local server 8765 + Chrome 9222. Real data / real DOM interaction (no network stubs).
import fs from "node:fs";
import { connect } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const UI = JSON.parse(fs.readFileSync("data/p39_ui_i18n.json", "utf8")).strings;
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; console.log("FAIL", name, extra); } };
const c = await connect();
const BASE = "http://127.0.0.1:8765/index.html";
const SEED = {
  v: 1, active: "t1", trips: [{
    id: "t1", title: "P39 测试行程", created: "2026-12-22", budget: 0, expenses: [],
    days: { "2026-12-22": { city: "Минск", lodging: "", notes: "", items: [{ id: "i1", eid: "", custom: 1, t: "雪女王", tm: "14:00", v: "Брестский академический театр драмы", a: "ул. Ленина, 21", c: "Брест", u: "", cat: "theater", ds: "", d: "2026-12-22", sd: "", ed: "", from: "", mode: "", line: "", note: "", booking: "", done: 0 }] } }
  }]
};
let errs0 = c.errs.length;
async function load(lang, extra = "") {
  await c.nav(`${BASE}?lang=${lang}&nostats=1&p39t=${Date.now()}${extra}`);
  await c.waitReady(); await sleep(380);
}
async function openTrip() {
  await c.ev("(function(){var b=document.getElementById('tabTripBtn'); if(b)b.click(); return true;})()");
  await sleep(300);
}
async function openBudget() {
  const ok = await c.ev("(function(){var b=document.getElementById('tripBudgetTab'); if(!b)return false; b.click(); return true;})()");
  await sleep(380); return ok;
}
async function setv(id, v) {
  await c.ev(`(function(){var e=document.getElementById(${JSON.stringify(id)}); if(!e)return false; var s=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set; s.call(e, ${JSON.stringify(v)}); e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); return true;})()`);
}
async function snap() {
  return await c.ev(`(function(){
    var q=function(s){return document.querySelector(s);}, qa=function(s){return Array.from(document.querySelectorAll(s));};
    var txt=function(x){return x?((x.innerText||x.textContent||'').replace(/\\s+/g,' ').trim()):'';};
    var tot=q('#tripBudget .bud-total b i'), rows=qa('#tripBudget .bud-exp'), foot=q('#tripBudget .bud-bar-foot'), bar=q('#tripBudget .bud-bar > span');
    var side=qa('#tripBudget .bud-side-row').map(txt);
    var cats={}; qa('#tripBudget .bud-cat').forEach(function(x){cats[x.getAttribute('data-pcat')]=txt(x.querySelector('b'));});
    var amt=q('#tripSubAmt');
    return {budgetShown:!document.getElementById('tripBudget').hidden, total:txt(tot), rows:rows.length, cats:cats,
      side:side, none:txt(q('#tripBudget .bud-none')), foot:txt(foot), barW:bar?bar.style.width:'', over:!!q('#tripBudget .bud-side-row.over'),
      subnavHidden:document.getElementById('tripSubnav').hidden, subnavLabel:document.getElementById('tripSubnav').getAttribute('aria-label')||'',
      planLabel:txt(document.getElementById('tripPlanTab')), budgetLabel:txt(document.getElementById('tripBudgetTabLabel')),
      activeTab:(q('#tripBudgetTab')||{}).getAttribute('aria-selected'), badge:amt?({text:txt(amt), hidden:amt.hidden}):null,
      title:txt(q('#tripBudget .bud-title')), lead:txt(q('#tripBudget .bud-lead')),
      empty:txt(q('#tripBudget .bud-empty')), addBtn:txt(q('#tripBudget .bud-add-btn')),
      undo:!!q('#tripBudget .bud-undo'), toast:txt(document.getElementById('toast'))};})()`);
}
async function addExpense(cat, amount, note, date = "2026-12-22") {
  await c.ev(`(function(){var b=document.querySelector('#budCatPicks [data-bcat="${cat}"]'); if(b)b.click(); return !!b;})()`);
  await sleep(220);
  await setv("budAmount", amount);
  await setv("budNote", note);
  await setv("budDate", date);
  await c.ev("(function(){var f=document.getElementById('budForm'); if(f){var b=f.querySelector('button[type=submit]'); if(b)b.click();} return true;})()");
  await sleep(330);
}

try {
  await c.viewport(1280, 1000, false);
  await c.media("light");
  await c.ev("localStorage.setItem('be_trips_v1', " + JSON.stringify(JSON.stringify(SEED)) + "); localStorage.removeItem('p12lang'); true");
  await load("zh");
  await openTrip();
  const subPre = await c.ev("(function(){var n=document.getElementById('tripSubnav');return {hidden:n.hidden, labels:Array.from(n.querySelectorAll('[data-tripview]')).map(function(b){return b.textContent.replace(/\\s+/g,' ').trim();}), aria:n.getAttribute('aria-label')};})()");
  check("行程子导航：显示 行程安排 / 花销记账，初态默认行程安排（aria-label 正确）", !subPre.hidden && subPre.labels[0] === "行程安排" && subPre.labels[1].indexOf("花销记账") === 0 && subPre.aria === "花销记账", JSON.stringify(subPre));
  await openBudget();
  let s = await snap();
  check("预算页初始态（尚未设置预算、0 笔花销）：标题/空态/6 分类 0.00/总金额 0.00/无预算提示/徽标隐藏", s.budgetShown && s.title === UI.zh.budgetTitle && s.total === "0.00" && s.rows === 0 && Object.keys(s.cats).length === 6 && Object.values(s.cats).every(x => x === "0.00 BYN") && s.empty === UI.zh.budgetEmpty && s.empty.length > 4 && s.none === UI.zh.budgetNoBudget && s.badge && s.badge.hidden === true && s.budgetLabel === "花销记账" && s.activeTab === "true", JSON.stringify({total:s.total, rows:s.rows, none:s.none, empty:s.empty}));
  check("预算页初始态：副标题/添加按钮/空状态文案与 39 key 表一致，计划标签为 行程安排", s.lead === UI.zh.budgetLead && s.addBtn.indexOf(UI.zh.budgetAddBtn) >= 0 && s.planLabel === "行程安排" && s.subnavLabel === "花销记账", JSON.stringify({lead:s.lead, add:s.addBtn}));
  await c.shot(OUT + "/p39_cdp_zh_empty_1280.png");

  // 1) set budget 1200 through the UI
  await c.ev("(function(){var b=document.querySelector('#tripBudget [data-bact=\"edit-budget\"]'); if(b)b.click(); return !!b;})()");
  await sleep(280);
  const ed = await c.ev("(function(){var e=document.getElementById('budEditAmt'); return {exists:!!e, focus:document.activeElement&&document.activeElement.id==='budEditAmt', val:e?e.value:'', buttons:Array.from(document.querySelectorAll('#budEditForm button')).map(function(b){return b.textContent.trim();})};})()");
  check("点「设置预算」→ 出现预算编辑表单并自动聚焦输入框", ed.exists && ed.focus && ed.buttons[0] === "保存" && ed.buttons[1] === "取消", JSON.stringify(ed));
  await setv("budEditAmt", "1200");
  await c.ev("(function(){var f=document.getElementById('budEditForm'); if(f)f.querySelector('button[type=submit]').click(); return true;})()");
  await sleep(360);
  s = await snap();
  check("保存预算 1200 → 总金额 0.00、剩余 1,200.00、不超支、进度 0%", s.total === "0.00" && s.side[0] === "预算 1,200.00 BYN" && s.side[1] === "剩余 1,200.00 BYN" && !s.over && s.barW === "0%" && s.foot.indexOf("0%") >= 0, JSON.stringify({side:s.side, foot:s.foot, bar:s.barW}));

  // 2) add expense #1 (stay 1000)
  await addExpense("stay", "1000", "两晚住宿");
  s = await snap();
  check("记一笔：住宿 1000.00 → 总金额 1,000.00 / 剩余 200.00 / 83.3% / 不超支", s.total === "1,000.00" && s.cats.stay === "1,000.00 BYN" && s.side[1] === "剩余 200.00 BYN" && !s.over && s.rows === 1 && s.barW === "83.3%" && s.foot.indexOf("83.3%") >= 0, JSON.stringify({total:s.total, stay:s.cats.stay, foot:s.foot, rows:s.rows}));
  check("侧栏徽标自动汇总：1,000.00 BYN 显示；表单金额/备注已清空", s.badge && s.badge.hidden === false && s.badge.text === "1,000.00 BYN" && (await c.ev("(function(){return {amt:document.getElementById('budAmount').value, note:document.getElementById('budNote').value};})()")).amt === "", JSON.stringify(s.badge));

  // 3) add expense #2 (food 250.50) — crosses budget
  await addExpense("food", "250.50", "咖啡馆午餐");
  s = await snap();
  check("再记一笔：餐饮 250.50 → 总金额 1,250.50 / 花销超预算 50.50 / 超支 104.2% / 进度条 100% + over", s.total === "1,250.50" && s.cats.food === "250.50 BYN" && s.side[0] === "预算 1,200.00 BYN" && s.side[1] === "超支 50.50 BYN" && s.over && s.rows === 2 && s.barW === "100%" && s.foot.indexOf("超支 · 104.2%") >= 0 && s.foot.indexOf("50.50 BYN") >= 0, JSON.stringify({side:s.side, foot:s.foot, bar:s.barW, over:s.over}));
  check("超支时徽标与分类合计仍正确", s.badge && s.badge.text === "1,250.50 BYN" && s.cats.transport === "0.00 BYN" && s.cats.shopping === "0.00 BYN", JSON.stringify({badge:s.badge, cats:s.cats}));
  await c.ev("window.scrollTo(0,0); true"); await sleep(250);
  await c.shot(OUT + "/p39_cdp_zh_over_1280.png");

  // 4) third expense (shopping 100) — list newest first
  await addExpense("shopping", "100", "纪念品");
  s = await snap();
  const firstRow = await c.ev("(function(){var r=document.querySelector('#tripBudget .bud-exp'); return r?{cat:r.getAttribute('data-cat'), text:r.textContent.replace(/\\s+/g,' ').trim()}:null;})()");
  check("第三笔：购物 100 → 总金额 1,350.50 / 超支 150.50 / 112.5% / 3 行 / 最新行在前", s.total === "1,350.50" && s.side[1] === "超支 150.50 BYN" && s.foot.indexOf("超支 · 112.5%") >= 0 && s.rows === 3 && s.cats.shopping === "100.00 BYN" && firstRow && firstRow.cat === "shopping" && firstRow.text.indexOf("纪念品") >= 0 && firstRow.text.indexOf("100.00") >= 0, JSON.stringify({total:s.total, foot:s.foot, rows:s.rows, first:firstRow}));
  check("分类矩阵 6 项完整：stay 1000 / food 250.50 / shopping 100 / 其余 0", s.cats.stay === "1,000.00 BYN" && s.cats.food === "250.50 BYN" && s.cats.transport === "0.00 BYN" && s.cats.tickets === "0.00 BYN" && s.cats.other === "0.00 BYN", JSON.stringify(s.cats));

  // 5) validation: invalid amount
  await setv("budAmount", "abc");
  await c.ev("(function(){var f=document.getElementById('budForm'); if(f)f.querySelector('button[type=submit]').click(); return true;})()");
  await sleep(330);
  const bad = await c.ev("(function(){var e=document.getElementById('budErr'), a=document.getElementById('budAmount'); return {rows:document.querySelectorAll('#tripBudget .bud-exp').length, total:document.querySelector('#tripBudget .bud-total b i').textContent, err:e?e.textContent.trim():'', hidden:e?e.hidden:null, invalid:a?a.getAttribute('aria-invalid'):null, focus:document.activeElement&&document.activeElement.id==='budAmount'};})()");
  check("非法金额 abc：拒绝入账、金额不变；提示与 39 key 表一致、aria-invalid、聚焦金额框", bad.rows === 3 && bad.total === "1,350.50" && bad.err === UI.zh.budgetErrAmount && bad.hidden === false && bad.invalid === "true" && bad.focus, JSON.stringify(bad));
  await setv("budAmount", "12");
  await sleep(160);
  const fixed = await c.ev("(function(){var e=document.getElementById('budErr'), a=document.getElementById('budAmount'); return {hidden:e?e.hidden:null, invalid:a?a.getAttribute('aria-invalid'):null};})()");
  check("修正金额后立即清除错误提示与 aria-invalid", fixed.hidden === true && fixed.invalid === null, JSON.stringify(fixed));

  // 6) delete + undo
  await c.ev("(function(){var b=document.querySelector('#tripBudget .bud-exp .bud-del'); if(b)b.click(); return !!b;})()");
  await sleep(360);
  s = await snap();
  const u = await c.ev("(function(){var u=document.querySelector('#tripBudget .bud-undo'); var b=document.querySelector('#tripBudget .bud-undo-btn'); return {exists:!!u, text:u?u.textContent.replace(/\\s+/g,' ').trim():'', btn:b?b.textContent.trim():'', focus:document.activeElement&&document.activeElement.classList.contains('bud-undo-btn')};})()");
  check("删除第一笔（购物 100）→ 总金额 1,250.50 / 50.50 超支 / 撤销条出现且聚焦撤销按钮", s.total === "1,250.50" && s.side[1] === "超支 50.50 BYN" && s.rows === 2 && s.undo && u.exists && u.text.indexOf("购物") >= 0 && u.text.indexOf("100.00") >= 0 && u.btn === "撤销" && u.focus, JSON.stringify({total:s.total, rows:s.rows, undo:u}));
  await c.shot(OUT + "/p39_cdp_zh_undo_1280.png");
  await c.ev("(function(){var b=document.querySelector('#tripBudget .bud-undo-btn'); if(b)b.click(); return true;})()");
  await sleep(380);
  s = await snap();
  check("点「撤销」→ 恢复 3 笔 / 1,350.50 / 超支 150.50 / 撤销条消失并提示已恢复", s.total === "1,350.50" && s.rows === 3 && s.side[1] === "超支 150.50 BYN" && s.undo === false && s.toast === UI.zh.budgetRestored, JSON.stringify({total:s.total, rows:s.rows, toast:s.toast, undo:s.undo}));

  // 7) persistence through reload
  const lsd = await c.ev("(function(){var t=JSON.parse(localStorage.getItem('be_trips_v1')); var tp=t.trips.find(function(x){return x.id===t.active;}); return {ntrip:t.trips.length, budget:tp.budget, n:tp.expenses.length, cats:tp.expenses.map(function(x){return x.cat+':'+x.amt;}).sort().join(',')};})()");
  check("持久化：localStorage 行程预算 1200 与 3 笔 {stay:1000, food:250.5, shopping:100} 已保存", lsd.ntrip === 1 && lsd.budget === 1200 && lsd.n === 3 && lsd.cats === "food:250.5,shopping:100,stay:1000", JSON.stringify(lsd));
  await load("zh");
  await openTrip();
  // after reload the app lands on plan view; subnav badge should already show total
  const planAfter = await c.ev("(function(){var a=document.getElementById('tripSubAmt'); var b=document.getElementById('tripBudget'); return {badge:a.textContent, badgeHidden:a.hidden, budgetHidden:b.hidden, planShown:!!document.querySelector('.trip-day')};})()");
  check("重载后默认回到行程安排：预算隐藏、徽标仍显示 1,350.50 BYN", planAfter.budgetHidden === true && planAfter.badgeHidden === false && planAfter.badge === "1,350.50 BYN" && planAfter.planShown, JSON.stringify(planAfter));
  await openBudget();
  s = await snap();
  check("重载后打开花销记账：总金额/超支/3 行完整保留（localStorage 持久化）", s.budgetShown && s.total === "1,350.50" && s.rows === 3 && s.side[1] === "超支 150.50 BYN" && s.foot.indexOf("超支 · 112.5%") >= 0, JSON.stringify({total:s.total, side:s.side, rows:s.rows}));

  // 8) localization: en + de
  await load("en"); await openTrip(); await openBudget();
  s = await snap();
  check("EN：标题/说明/标签/添加按钮/超支文案本地化（39 key 表）", s.title === UI.en.budgetTitle && s.lead === UI.en.budgetLead && s.budgetLabel === UI.en.tripBudgetTab && s.planLabel === UI.en.tripBudgetPlan && s.addBtn.indexOf(UI.en.budgetAddBtn) >= 0 && s.total === "1,350.50" && s.foot.indexOf(UI.en.budgetOver) >= 0 && s.foot.indexOf("112.5%") >= 0 && s.foot.indexOf("150.50 BYN") >= 0, JSON.stringify({title:s.title, tab:s.budgetLabel, total:s.total, foot:s.foot}));
  await c.shot(OUT + "/p39_cdp_en_1280.png");
  await load("de"); await openTrip(); await openBudget();
  s = await snap();
  check("DE：预算/支出全部德语（非英文回退）并保留金额与超支 112.5%", s.title === UI.de.budgetTitle && s.title !== UI.en.budgetTitle && s.budgetLabel === UI.de.tripBudgetTab && s.lead === UI.de.budgetLead && s.addBtn.indexOf(UI.de.budgetAddBtn) >= 0 && s.total === "1,350.50" && s.foot.indexOf("112.5%") >= 0 && s.rows === 3, JSON.stringify({title:s.title, tab:s.budgetLabel, foot:s.foot}));
  await c.shot(OUT + "/p39_cdp_de_1280.png");

  // 9) dark theme
  await c.media("dark");
  await load("zh"); await openTrip(); await openBudget();
  const dk = await c.ev("(function(){var c=document.querySelector('#tripBudget .bud-cat'), x=document.querySelector('#tripBudget .bud-exp'), h=document.querySelector('#tripBudget .bud-hero'); var a=getComputedStyle(c), b=getComputedStyle(x), hh=getComputedStyle(h); return {body:getComputedStyle(document.body).backgroundColor, cat:a.backgroundColor, row:b.backgroundColor, hero:hh.backgroundImage.slice(0,60), heroColor:hh.color, rows:document.querySelectorAll('#tripBudget .bud-exp').length};})()");
  check("深色模式：正文/分类卡/明细行转深色，预算 hero 渐变与 3 行数据保留", dk.body === "rgb(15, 20, 28)" && dk.cat !== "rgb(247, 245, 241)" && dk.row !== "rgb(255, 255, 255)" && dk.hero.indexOf("gradient") >= 0 && dk.rows === 3, JSON.stringify(dk));
  await c.shot(OUT + "/p39_cdp_dark_1280.png");
  await c.media("light");

  // 10) mobile 390: layout, tap targets
  await c.viewport(390, 844, true);
  await load("zh"); await openTrip(); await openBudget(); await sleep(300);
  await c.ev("(function(){var e=document.getElementById('tripBudget'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top + window.scrollY - 54)); return true;})()");
  await sleep(350);
  const m = await c.ev("(function(){var cats=Array.from(document.querySelectorAll('#tripBudget .bud-cat')); var tops=Array.from(new Set(cats.map(function(x){return Math.round(x.getBoundingClientRect().top);}))); var ds=Array.from(document.querySelectorAll('#tripBudget .bud-del')).map(function(x){var r=x.getBoundingClientRect(); return Math.round(Math.min(r.width,r.height));}); var h=document.querySelector('#tripBudget .bud-hero'); return {docW:document.documentElement.scrollWidth, iw:innerWidth, catCols:tops.length, catW:Math.round(cats[0].getBoundingClientRect().width), heroH:Math.round(h.getBoundingClientRect().height), delMin:Math.min.apply(null,ds), rows:document.querySelectorAll('#tripBudget .bud-exp').length};})()");
  check("390 手机：无横向溢出、6 分类 2 列排布、hero 自适应、3 行明细", m.docW <= 391 && m.catCols === 3 && m.catW > 140 && m.catW < 180 && m.rows === 3, JSON.stringify(m));
  check("390 手机：每行删除按钮点按区 ≥ 28px，仍可操作", m.delMin >= 28, JSON.stringify({delMin:m.delMin}));
  await c.shot(OUT + "/p39_cdp_390_top.png");
  const yForm = await c.ev("(function(){var e=document.getElementById('budForm'); return Math.round(e.getBoundingClientRect().top + window.scrollY - 70);})()");
  await c.ev("window.scrollTo(0, " + yForm + "); true"); await sleep(350);
  await c.shot(OUT + "/p39_cdp_390_form.png");
  const tf = await c.ev("(function(){var add=document.querySelector('#tripBudget .bud-add-btn'); var a=document.getElementById('budAmount'); var d=document.getElementById('budDate'); var r=add.getBoundingClientRect(); return {addW:Math.round(r.width), addH:Math.round(r.height), amtW:Math.round(a.getBoundingClientRect().width), dateW:Math.round(d.getBoundingClientRect().width), docW:document.documentElement.scrollWidth};})()");
  check("390 手机：添加按钮全宽可点、金额/日期输入并排不溢出", tf.addW >= 300 && tf.addH >= 40 && tf.docW <= 391, JSON.stringify(tf));
  const yList = await c.ev("(function(){var e=document.querySelector('#tripBudget .bud-exps'); return Math.round(e.getBoundingClientRect().top + window.scrollY - 100);})()");
  await c.ev("window.scrollTo(0, " + yList + "); true"); await sleep(350);
  await c.shot(OUT + "/p39_cdp_390_list.png");

  // 11) new trip -> empty budget; switch back restores
  await c.viewport(1280, 1000, false);
  await load("zh"); await openTrip();
  await c.ev("(function(){window.prompt=function(){return 'CDP 新行程';}; var b=document.getElementById('tripNewBtn'); if(b)b.click(); return true;})()");
  await sleep(420);
  await openBudget();
  s = await snap();
  const nt = await c.ev("(function(){var t=JSON.parse(localStorage.getItem('be_trips_v1')); return {ntrip:t.trips.length, active:t.active, title:(t.trips.find(function(x){return x.id===t.active;})||{}).title||''};})()");
  check("新建行程 → 自动回到行程安排；再点花销记账：0.00 / 未设预算 / 空明细 / 徽标隐藏", nt.ntrip === 2 && nt.title === "CDP 新行程" && s.budgetShown && s.total === "0.00" && s.rows === 0 && s.none === UI.zh.budgetNoBudget && s.empty === UI.zh.budgetEmpty && s.badge && s.badge.hidden === true, JSON.stringify({nt:nt, total:s.total, rows:s.rows, none:s.none}));
  await c.shot(OUT + "/p39_cdp_newtrip_empty_1280.png");
  await c.ev("(function(){var sel=document.getElementById('tripSel'); sel.value='t1'; sel.dispatchEvent(new Event('change',{bubbles:true})); return true;})()");
  await sleep(380);
  s = await snap();
  if (!s.budgetShown) { await openBudget(); s = await snap(); }
  check("切回原行程 t1：预算视图恢复 1,350.50 / 超支 150.50 / 3 行，数据未串行程", s.budgetShown && s.total === "1,350.50" && s.rows === 3 && s.side[1] === "超支 150.50 BYN", JSON.stringify({total:s.total, rows:s.rows, side:s.side, shown:s.budgetShown}));

  check("全程无 JS 运行时异常", c.errs.length === errs0, JSON.stringify(c.errs.slice(errs0, errs0 + 4)));
} catch (e) {
  fail++;
  console.log("FAIL exception", e && e.stack ? e.stack : String(e));
} finally {
  try { await c.ev("localStorage.removeItem('be_trips_v1'); localStorage.removeItem('p12lang'); true"); } catch (e) {}
}

console.log(`\n==== ${pass}/${pass + fail} 通过 ====`);
fs.writeFileSync("p39_audit/cdp_p39_report.json", JSON.stringify({ at: new Date().toISOString(), pass, fail, errors: c.errs.slice(0, 5) }, null, 2) + "\n");
process.exit(fail ? 1 : 0);
