// P40 CDP: 「我的行程」的“出行与预订工具”前置醒目卡片
// Local server 8765 + Chrome 9222. Real DOM interaction, no stubs.
import fs from "node:fs";
import { connect } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const UI = JSON.parse(fs.readFileSync("data/p40_ui_i18n.json", "utf8")).strings;
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; console.log("FAIL", name, extra); } };
const c = await connect();
const BASE = "http://127.0.0.1:8765/index.html";
const errs0 = c.errs.length;

async function load(lang, tag = "") {
  await c.nav(`${BASE}?lang=${lang}&nostats=1&p40t=${Date.now()}${tag}`);
  await c.waitReady(); await sleep(380);
}
async function openTrip() { await c.ev("(function(){var b=document.getElementById('tabTripBtn'); if(b)b.click(); return true;})()"); await sleep(320); }
async function openEvents() { await c.ev("(function(){var b=document.getElementById('tabEventsBtn'); if(b)b.click(); return true;})()"); await sleep(260); }
async function toggleTools() { await c.ev("(function(){var b=document.getElementById('tripToolsToggle'); if(b)b.click(); return true;})()"); await sleep(260); }
async function clearTrips() { await c.ev("localStorage.removeItem('be_trips_v1'); localStorage.removeItem('be_trip_tools_collapsed_v2'); localStorage.removeItem('be_trip_tools_collapsed'); true"); }
async function clearView() { await c.ev("window.scrollTo(0,0); true"); await sleep(100); }

async function info() {
  return await c.ev(`(function(){
    var q=function(s){return document.querySelector(s);};
    var g=function(el){if(!el)return {}; var r=el.getBoundingClientRect(); return {top:Math.round(r.top+scrollY),h:Math.round(r.height),w:Math.round(r.width),bottom:Math.round(r.bottom+scrollY)};};
    var wr=document.getElementById('tripLinksWrap'), links=[].slice.call(document.querySelectorAll('#tripLinks .qlink'));
    var cs=wr?getComputedStyle(wr):null, t=document.getElementById('tripToolsTitle');
    return {cls:document.getElementById('tripSection').className,
      wrap:g(wr), picker:g(document.getElementById('tripPicker')), body:g(document.getElementById('tripBody')), hint:g(document.getElementById('tripHint')), subnav:g(document.getElementById('tripSubnav')),
      wrapDisp:cs?cs.display:'', wrapOrder:cs?cs.order:'', linkDisp:getComputedStyle(document.getElementById('tripLinks')).display,
      wrapFlex:getComputedStyle(document.getElementById('tripLinks')).flexWrap, linkOverflow:getComputedStyle(document.getElementById('tripLinks')).overflowX,
      links:links.length, linkVis:links.filter(function(a){var r=a.getBoundingClientRect();return r.width>10&&r.height>10&&getComputedStyle(a).display!=='none';}).length,
      linksText:links.map(function(a){return a.textContent.replace(/\\s+/g,' ').trim();}),
      linkHeights:links.map(function(a){return Math.round(a.getBoundingClientRect().height);}),
      linkScrollW:document.getElementById('tripLinks').scrollWidth, linkClientW:document.getElementById('tripLinks').clientWidth,
      title:t?t.textContent:'', kicker:(q('.trip-links-kicker')||{}).textContent||'', sub:(q('.trip-links-sub')||{}).textContent||'',
      exp:document.getElementById('tripToolsToggle').getAttribute('aria-expanded'), toggleLbl:document.getElementById('tripToolsToggleLabel').textContent,
      toggleH:Math.round(document.getElementById('tripToolsToggle').getBoundingClientRect().height),
      ariaWrap:wr?wr.getAttribute('aria-labelledby'):'', region:wr?wr.getAttribute('role'):'', ariaCtl:document.getElementById('tripToolsToggle').getAttribute('aria-controls'),
      docW:document.documentElement.scrollWidth, clientW:document.documentElement.clientWidth, scrollY:Math.round(scrollY),
      store:localStorage.getItem('be_trip_tools_collapsed_v2'), oldStore:localStorage.getItem('be_trip_tools_collapsed'),
      wrapBg:cs?cs.backgroundImage.slice(0,120):'', wrapBorder:cs?cs.borderColor:'', titleColor:t?getComputedStyle(t).color:'', subColor:cs?getComputedStyle(q('.trip-links-sub')).color:'',
      linkBg:links[0]?getComputedStyle(links[0]).backgroundColor:'', linkColor:links[0]?getComputedStyle(links[0]).color:''};
  })()`);
}

try {
  await c.viewport(1280, 1000, false);
  await c.media("light");
  await clearTrips();
  await load("zh");
  await openTrip();
  let s = await info();
  check("空行程：工具卡在搜索/列表之前，不再是底部折叠条 (order 1)", s.cls.indexOf("trip-is-empty") >= 0 && s.wrap.top < s.picker.top && s.wrap.top < s.hint.top && s.wrapOrder === "1", JSON.stringify({wrap:s.wrap,picker:s.picker,hint:s.hint,order:s.wrapOrder}));
  check("空行程：默认展开，可见 9 个链接（全部显示、无横向隐藏）", s.exp === "true" && s.links === 9 && s.linkVis === 9 && s.linkDisp !== "none" && s.wrap.h >= 150, JSON.stringify({links:s.links,vis:s.linkVis,exp:s.exp,h:s.wrap.h}));
  check("语义/无障碍：region+aria-labelledby+toggle aria-controls/expanded", s.region === "region" && s.ariaWrap === "tripToolsTitle" && s.ariaCtl === "tripLinks" && s.ariaCtl === "tripLinks", JSON.stringify({region:s.region,ariaWrap:s.ariaWrap,ctl:s.ariaCtl}));
  check("卡片文案与 P40 i18n 表一致（眉题/说明），标题为 出行与预订工具", s.title === "出行与预订工具" && s.kicker === UI.zh.tripToolsKicker && s.sub === UI.zh.tripToolsSub, JSON.stringify({title:s.title,kicker:s.kicker,sub:s.sub}));
  check("桌面端链接采用换行布局（3 行以内、不被裁剪）", s.wrapFlex === "wrap" && s.linkScrollW <= s.linkClientW + 2 && s.linkHeights.every(x => x >= 36), JSON.stringify({flex:s.wrapFlex,sw:s.linkScrollW,cw:s.linkClientW,heights:s.linkHeights}));
  check("背景为显著渐变卡片，不是旧版普通底色", s.wrapBg.indexOf("linear-gradient") >= 0 && s.wrapBorder !== "" && s.wrap.h >= 150, JSON.stringify({bg:s.wrapBg,border:s.wrapBorder}));
  await c.shot(OUT + "/p40_cdp_empty_1280.png");

  // 旧折叠状态迁移：仅旧 key=1，新 key 不存在 → 仍默认展开，旧 key 被清理
  await c.ev("localStorage.setItem('be_trip_tools_collapsed','1'); localStorage.removeItem('be_trip_tools_collapsed_v2'); true");
  await load("zh", "&mig=1");
  await openTrip();
  s = await info();
  check("旧折叠 key=1 不继承（默认展开），旧 key 被清理，新 key 为空", s.exp === "true" && s.linkVis === 9 && s.oldStore === null && s.store === null, JSON.stringify({exp:s.exp,old:s.oldStore,store:s.store}));

  // 收起/展开 + v2 持久化
  await toggleTools();
  s = await info();
  check("收起：aria-expanded=false、label=展开、链接隐藏、卡片变矮、v2=1", s.exp === "false" && s.toggleLbl === "展开" && s.linkDisp === "none" && s.wrap.h < 100 && s.store === "1", JSON.stringify({exp:s.exp,lbl:s.toggleLbl,h:s.wrap.h,store:s.store}));
  await clearView();
  await c.shot(OUT + "/p40_cdp_collapsed_1280.png");
  await toggleTools();
  s = await info();
  check("再展开：aria-expanded=true、label=收起、9 个链接回来、v2=0", s.exp === "true" && s.toggleLbl === "收起" && s.linkVis === 9 && s.store === "0", JSON.stringify({exp:s.exp,lbl:s.toggleLbl,vis:s.linkVis,store:s.store}));

  // 加入一个真实活动 → 非空行程仍在顶部
  await openEvents();
  const added = await c.ev("(function(){var b=document.querySelector('.card .trip-add'); if(!b)return false; b.click(); return true;})()");
  await sleep(300);
  await openTrip();
  s = await info();
  check("非空行程：工具卡在搜索/行程列表之前，仍默认展开", added && s.wrap.top < s.picker.top && s.picker.top < s.body.top && s.exp === "true" && s.linkVis === 9, JSON.stringify({wrap:s.wrap,picker:s.picker,body:s.body}));
  await clearView();
  await c.shot(OUT + "/p40_cdp_filled_1280.png");

  // 预算视图隐藏工具卡（行程安排/花销记账互斥），切回恢复
  await c.ev("(function(){var b=document.getElementById('tripBudgetTab'); if(b)b.click(); return true;})()"); await sleep(300);
  s = await info();
  const budgetShown = await c.ev("getComputedStyle(document.getElementById('tripBudget')).display !== 'none'");
  check("花销记账子视图：工具卡不占位（display none），预算面板显示", s.wrapDisp === "none" && budgetShown, JSON.stringify({wrapDisp:s.wrapDisp,budgetShown}));
  await c.ev("(function(){var b=document.getElementById('tripPlanTab'); if(b)b.click(); return true;})()"); await sleep(280);
  s = await info();
  check("切回行程安排：工具卡恢复显示且仍展开", s.wrapDisp !== "none" && s.exp === "true", JSON.stringify({disp:s.wrapDisp,exp:s.exp}));

  // DE 本地化
  await load("de", "&de=1");
  await openTrip();
  s = await info();
  check("德语：标题来自既有 76 语 UI（Reise- und Buchungstools），不是中文残留", s.title === "Reise- und Buchungstools" && s.title !== "出行与预订工具", JSON.stringify({title:s.title}));
  check("德语眉题/说明匹配 P40_UI.de，toggle 为 Einklappen", s.kicker === UI.de.tripToolsKicker && s.sub === UI.de.tripToolsSub && s.toggleLbl === "Einklappen" && s.kicker !== UI.en.tripToolsKicker, JSON.stringify({kicker:s.kicker,sub:s.sub,lbl:s.toggleLbl}));
  await clearView();
  await c.shot(OUT + "/p40_cdp_de_1280.png");
  await load("zh", "&back=1");

  // 深色
  await c.media("dark");
  await load("zh", "&dark=1");
  await openTrip();
  s = await info();
  check("深色：工具卡为深色渐变/深色链接，无浅色残留", s.wrapBg.indexOf("rgb(30, 42, 71)") >= 0 && s.linkBg === "rgb(22, 28, 39)" && s.titleColor === "rgb(241, 244, 248)", JSON.stringify({bg:s.wrapBg,linkBg:s.linkBg,title:s.titleColor}));
  await clearView();
  await c.shot(OUT + "/p40_cdp_dark_1280.png");

  // 390 手机：卡片靠前、9 个链接全部换行可见（不是横向滚动条）
  await c.media("light"); await c.viewport(390, 844, true);
  await clearTrips(); await load("zh", "&m=1");
  await openTrip();
  s = await info();
  check("手机空行程：工具卡在 picker 前 (order 1)，默认展开且更高（多行链接）", s.cls.indexOf("trip-is-empty") >= 0 && s.wrap.top < s.picker.top && s.exp === "true" && s.wrap.h >= 280, JSON.stringify({wrap:s.wrap,picker:s.picker,h:s.wrap.h,order:s.wrapOrder}));
  check("手机：9 个链接全部 wrap 可见，无横向滚动/裁切，无页面横溢", s.wrapFlex === "wrap" && s.linkVis === 9 && s.linkScrollW <= s.linkClientW + 2 && s.docW <= s.clientW + 1, JSON.stringify({vis:s.linkVis,sw:s.linkScrollW,cw:s.linkClientW,docW:s.docW,clientW:s.clientW}));
  check("手机：链接/开关触控高度 ≥40px", s.linkHeights.every(x => x >= 40) && s.toggleH >= 40, JSON.stringify({heights:s.linkHeights,toggleH:s.toggleH}));
  await c.ev("window.scrollTo(0, document.getElementById('tripLinksWrap').getBoundingClientRect().top + scrollY - 70); true"); await sleep(200);
  await c.shot(OUT + "/p40_cdp_390_top.png");
  await toggleTools();
  s = await info();
  check("手机收起：卡片缩成单行快捷条，高度 <120，label=展开", s.exp === "false" && s.wrap.h < 120 && s.toggleLbl === "展开" && s.linkDisp === "none", JSON.stringify({h:s.wrap.h,lbl:s.toggleLbl}));
  await c.shot(OUT + "/p40_cdp_390_collapsed.png");
  await toggleTools();
  await c.ev("window.scrollTo(0, document.getElementById('tripLinksWrap').getBoundingClientRect().top + scrollY + 300); true"); await sleep(220);
  await c.shot(OUT + "/p40_cdp_390_links.png");

  check("无 JS 运行时错误", c.errs.length === errs0, JSON.stringify(c.errs.slice(errs0, errs0 + 3)));
} finally { try { c.ws.close(); } catch {} }
console.log(`checks: ${pass}/${pass + fail}`);
process.exit(fail ? 1 : 0);
