// P35 CDP: sticky day nav, hero count sync, light/dark, desktop/mobile/RTL.
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p35_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const c = await connect();
let pass = 0, fail = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { pass++; console.log("PASS", name, detail ? "| " + detail : ""); }
  else { fail++; failures.push(name); console.log("FAIL", name, "|", detail || ""); }
}
const base = (lang, extra = "") => `http://127.0.0.1:8765/index.html?lang=${lang}&nostats=1&p35=${Date.now()}${extra}`;
const infoExpr = `(function(){
  var n=document.getElementById('dayNav'), s=document.getElementById('dayJump');
  var bs=document.querySelectorAll('.hero-stats .stat b');
  var groups=document.querySelectorAll('#list .day-group');
  var r=n?n.getBoundingClientRect():null, ns=n?getComputedStyle(n):null;
  return {iw:innerWidth, docW:document.documentElement.scrollWidth, docH:document.documentElement.scrollHeight, sy:Math.round(scrollY),
    hero:[bs[0]?bs[0].textContent:null,bs[1]?bs[1].textContent:null], count:document.getElementById('countLine').textContent.trim(), cards:document.querySelectorAll('#list .card').length,
    navHidden:n?n.hidden:null, navDisplay:ns?ns.display:null, navTop:r?Math.round(r.top):null, navBottom:r?Math.round(r.bottom):null, navW:r?Math.round(r.width):null, navH:r?Math.round(r.height):null, navPos:ns?ns.position:null, navBg:ns?ns.backgroundColor:null, navAria:n?n.getAttribute('aria-label'):null,
    opts:s?s.options.length:0, sel:s?s.value:null, selText:s&&s.selectedOptions[0]?s.selectedOptions[0].textContent:null, selAria:s?s.getAttribute('aria-label'):null,
    groupDates:Array.from(groups).map(function(g){return g.getAttribute('data-date')}),
    prevDisp:getComputedStyle(document.getElementById('dayPrev')).display, nextDisp:getComputedStyle(document.getElementById('dayNext')).display,
    todayHidden:document.getElementById('dayToday').hidden, todayDisabled:document.getElementById('dayToday').disabled, prevDisabled:document.getElementById('dayPrev').disabled, nextDisabled:document.getElementById('dayNext').disabled,
    dir:document.documentElement.getAttribute('dir')||''};
})()`;
const targetExpr = `(function(){var n=document.getElementById('dayNav'),s=document.getElementById('dayJump');var g=document.querySelector('#list .day-group[data-date="'+s.value+'"]');var nr=n.getBoundingClientRect(),gr=g?g.getBoundingClientRect():null;return {sel:s.value, sy:Math.round(scrollY), navTop:Math.round(nr.top), navBottom:Math.round(nr.bottom), targetTop:gr?Math.round(gr.top):null, prevDisabled:document.getElementById('dayPrev').disabled, nextDisabled:document.getElementById('dayNext').disabled, todayDisabled:document.getElementById('dayToday').disabled};})()`;

const pick = (i) => `(function(){var s=document.getElementById('dayJump'); if(!s||s.options.length<=${i}) return null; var v=s.options[${i}].value; s.value=v; s.dispatchEvent(new Event('change',{bubbles:true})); return v;})()`;

// ---------- 1440 light ----------
await c.viewport(1440, 900, false);
await c.media("light");
await c.nav(base("zh"));
await c.waitReady();
await sleep(700);
let d = await c.ev(infoExpr);
check("首屏两处数字与去重后列表一致（未来 N / 收录 M）", Number(d.hero[0]) === d.cards && Number(d.hero[1]) >= Number(d.hero[0]) && d.count.includes(String(d.cards)), JSON.stringify({ hero: d.hero, cards: d.cards, count: d.count }));
check("日期导航存在、位于活动列表上方且选项完整（动态天数）", d.navHidden === false && d.navDisplay !== "none" && d.opts === d.groupDates.length && d.opts >= 10 && d.sel === d.groupDates[0] && d.navPos === "sticky", JSON.stringify({ hidden: d.navHidden, opts: d.opts, groups: d.groupDates.length, sel: d.sel, pos: d.navPos }));
check("导航可访问名称/选中项文案（沿用现有 today / quickChipsLabel）", !!d.navAria && !!d.selAria && !!d.selText && /月/.test(d.selText) && /日/.test(d.selText) && d.selText.includes("个活动"), JSON.stringify({ navAria: d.navAria, selAria: d.selAria, text: d.selText }));
check("初始状态：上一日禁用、今日禁用、下一日可用", d.prevDisabled === true && d.nextDisabled === false && (d.todayHidden ? true : d.todayDisabled === true));
check("1440 无横向溢出", d.docW <= 1441, `docW=${d.docW} iw=${d.iw}`);

// sticky after scrolling
await c.ev("window.scrollTo(0, 1600); true");
await sleep(500);
let s1 = await c.ev(infoExpr);
check("粘性定位在滚动后生效（顶栏 8px 内）", s1.sy >= 1500 && s1.navTop >= 4 && s1.navTop <= 14 && s1.navBottom > s1.navTop + 40, JSON.stringify({ sy: s1.sy, top: s1.navTop, bottom: s1.navBottom }));

// select jump to the 3rd day
const chosen = await c.ev(pick(2));
await sleep(2300);
let t1 = await c.ev(targetExpr);
check("下拉选择第 3 天：平滑跳转后目标落在导航下方", !!chosen && t1.sel === chosen && t1.sy > 1500 && t1.targetTop >= t1.navBottom + 2 && t1.targetTop <= t1.navBottom + 28 && t1.navTop >= 4 && t1.navTop <= 14, JSON.stringify({ chosen, ...t1 }));
await c.shot(OUT + "/p35_cdp_light_1440_jump.png");

// next / prev
await c.ev("document.getElementById('dayNext').click(); true");
await sleep(2300);
let t2 = await c.ev(targetExpr);
const fourth = d.groupDates[3];
check("下一日按钮跳到第 4 天并更新选中", t2.sel === fourth && t2.targetTop >= t2.navBottom + 2 && t2.targetTop <= t2.navBottom + 28 && t2.prevDisabled === false, JSON.stringify({ want: fourth, ...t2 }));
await c.ev("document.getElementById('dayPrev').click(); true");
await sleep(2300);
let t3 = await c.ev(targetExpr);
check("上一日按钮回到第 3 天", t3.sel === chosen && t3.targetTop >= t3.navBottom + 2 && t3.targetTop <= t3.navBottom + 28, JSON.stringify({ want: chosen, ...t3 }));

// today
const hasToday = d.todayHidden === false;
const todayIso = d.groupDates[0];
if (hasToday) {
  await c.ev("document.getElementById('dayToday').click(); true");
  await sleep(2400);
  let t4 = await c.ev(targetExpr);
  check("今日按钮回到今天且禁用今日按钮", t4.sel === todayIso && t4.todayDisabled === true && t4.targetTop >= t4.navBottom + 2 && t4.targetTop <= t4.navBottom + 28, JSON.stringify(t4));
} else {
  check("今日按钮（今天无活动时隐藏）", d.todayHidden === true);
}

// tabs hide / show day nav
await c.ev("document.getElementById('tabNewBtn').click(); true");
await sleep(500);
let tabNew = await c.ev(`(function(){var n=document.getElementById('dayNav');return {disp:getComputedStyle(n).display, h:n.hidden, tab:document.getElementById('tabNewBtn').classList.contains('on')};})()`);
await c.ev("document.getElementById('tabEventsBtn').click(); true");
await sleep(700);
let tabBack = await c.ev(`(function(){var n=document.getElementById('dayNav');return {disp:getComputedStyle(n).display, h:n.hidden, tab:document.getElementById('tabEventsBtn').classList.contains('on'), opts:document.getElementById('dayJump').options.length};})()`);
check("切到新活动/法律等 tab 时隐藏日期条，回活动 tab 恢复", tabNew.disp === "none" && tabNew.tab === true && tabBack.disp !== "none" && tabBack.tab === true && tabBack.opts === d.opts, JSON.stringify({ tabNew, tabBack }));

// search no results hides nav, clearing restores
await c.ev("(function(){var q=document.getElementById('q');q.value='zzz-no-such-event-p35';q.dispatchEvent(new Event('input',{bubbles:true}));return true;})()");
await sleep(650);
let sr = await c.ev(`(function(){var n=document.getElementById('dayNav');return {disp:getComputedStyle(n).display, cards:document.querySelectorAll('#list .card').length, empty:!document.getElementById('empty').hidden, clear:document.getElementById('clearBtn').classList.contains('show')};})()`);
await c.ev("(function(){var b=document.getElementById('clearBtn'); if(b) b.click(); return true;})()");
await sleep(700);
let sr2 = await c.ev(`(function(){var n=document.getElementById('dayNav');return {disp:getComputedStyle(n).display, cards:document.querySelectorAll('#list .card').length, opts:document.getElementById('dayJump').options.length};})()`);
check("搜索无结果时隐藏日期条，清除搜索后恢复", sr.cards === 0 && sr.empty === true && sr.disp === "none" && sr2.cards === d.cards && sr2.disp !== "none" && sr2.opts === d.opts, JSON.stringify({ sr, sr2 }));
await c.ev("window.scrollTo(0,0); true"); await sleep(300);

// ---------- 1440 dark ----------
await c.media("dark");
await sleep(500);
let dk = await c.ev(infoExpr);
const chosenDk = await c.ev(pick(2));
await sleep(2300);
let tdk = await c.ev(targetExpr);
check("深色下日期条使用主题表面（不发白）并可正常跳转", dk.navBg === "rgb(22, 28, 39)" && dk.navTop >= 0 && tdk.sel === chosenDk && tdk.targetTop >= tdk.navBottom + 2 && tdk.targetTop <= tdk.navBottom + 28 && tdk.navTop >= 4 && tdk.navTop <= 14, JSON.stringify({ bg: dk.navBg, chosen: chosenDk, ...tdk }));
await c.shot(OUT + "/p35_cdp_dark_1440_jump.png");

// ---------- 390 light ----------
await c.viewport(390, 844, true);
await c.media("light");
await c.nav(base("zh"));
await c.waitReady();
await sleep(700);
let m = await c.ev(infoExpr);
check("390 手机：无横向溢出，日期条全宽、隐藏左右箭头、保留今日", m.iw === 390 && m.docW <= 391 && m.navHidden === false && m.navW >= 330 && m.navW <= 390 && m.prevDisp === "none" && m.nextDisp === "none" && m.todayHidden === d.todayHidden && m.opts === d.opts, JSON.stringify({ iw: m.iw, docW: m.docW, w: m.navW, prev: m.prevDisp, next: m.nextDisp, today: m.todayHidden, opts: m.opts }));
const chosenM = await c.ev(pick(2));
await sleep(2400);
let tm = await c.ev(targetExpr);
check("390 手机下拉跳转后目标位于粘性条下方且未横向偏移", tm.sel === chosenM && tm.targetTop >= tm.navBottom + 2 && tm.targetTop <= tm.navBottom + 28 && tm.navTop >= 4 && tm.navTop <= 14, JSON.stringify({ chosen: chosenM, ...tm }));
await c.shot(OUT + "/p35_cdp_light_390_jump.png");

// ---------- 390 dark ----------
await c.media("dark");
await sleep(500);
let md = await c.ev(infoExpr);
const chosenMd = await c.ev(pick(3));
await sleep(2400);
let tmd = await c.ev(targetExpr);
check("390 深色：主题表面正常、跳转正常、无溢出", md.navBg === "rgb(22, 28, 39)" && md.docW <= 391 && tmd.sel === chosenMd && tmd.targetTop >= tmd.navBottom + 2 && tmd.targetTop <= tmd.navBottom + 28, JSON.stringify({ bg: md.navBg, chosen: chosenMd, ...tmd }));
await c.shot(OUT + "/p35_cdp_dark_390_jump.png");

// ---------- 1440 dark RTL (Arabic) ----------
await c.viewport(1440, 900, false);
await c.media("dark");
await c.nav(base("ar"));
await c.waitReady();
await sleep(700);
let ar = await c.ev(infoExpr);
const chosenAr = await c.ev(pick(2));
await sleep(2400);
let tar = await c.ev(targetExpr);
check("阿拉伯语 RTL 深色：方向/文案/布局正常且跳转落点正确", ar.dir === "rtl" && ar.navHidden === false && ar.opts === d.opts && ar.navW <= 450 && ar.docW <= 1441 && tar.sel === chosenAr && tar.targetTop >= tar.navBottom + 2 && tar.targetTop <= tar.navBottom + 28 && !!ar.selText && /[\u0600-\u06FF]/.test(ar.selText), JSON.stringify({ dir: ar.dir, w: ar.navW, docW: ar.docW, text: ar.selText, chosen: chosenAr, ...tar }));
await c.shot(OUT + "/p35_cdp_dark_ar_1440_jump.png");

check("全程无 JS 运行时异常", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 5)));
console.log(`\n==== ${pass}/${pass + fail} ====`);
if (failures.length) console.log("FAILED:", failures.join(" | "));
fs.writeFileSync("p35_audit/cdp_p35_report.json", JSON.stringify({ at: new Date().toISOString(), pass, fail, failures, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
process.exit(fail ? 1 : 0);
