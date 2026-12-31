// P9 CDP（P63 后重写）：P63 简化首屏隐藏了大图 Hero/统计/标语；保留手机日期头地图徽章（88px / 阿拉伯语 56px）。
// 检查：P63 首屏精简、首卡更靠前、无横溢；390 / 320 地图徽章、动态日期；无 JS 错误。
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const OUT = "p63_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const c = await connect();
const results = [];
function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }

async function go(w, h, mobile, lang) {
  await c.viewport(w, h, mobile); await c.media("light");
  try { await c.ev("localStorage.clear(); sessionStorage.clear(); true"); } catch (e) {}
  await c.nav(`${BASE}?lang=${lang}&nostats=1&_=${Date.now()}`); await c.waitReady(); await c.ev("window.scrollTo(0,0); true"); await sleep(500);
}
async function probe() {
  return await c.ev(`(function(){
    var q=function(s){return document.querySelector(s)}; var cs=function(s){var x=q(s);return x?getComputedStyle(x).display:'missing'};
    var mini=q('.day-map-mini'), grp=q('#list .day-group');
    var visCard=q('#list .day-group > .grid .card');
    var absTop=function(x){return Math.round(x.getBoundingClientRect().top + scrollY)};
    return {art:cs('.hero-art'),stats:cs('.hero-stats'),quote:cs('.hero-quote'),guide:cs('.p63-guide'),navGuide:!!q('.p63-guide'),
      h1:(q('.hero h1')||{}).innerText||'',docW:document.documentElement.scrollWidth,innerW:innerWidth,
      heroBottom:Math.round(q('.hero').getBoundingClientRect().bottom),
      cardTop:absTop(visCard||q('#list .card')),
      cards:document.querySelectorAll('#list .card').length,
      mini:mini?{disp:getComputedStyle(mini).display,w:Math.round(mini.getBoundingClientRect().width),h:Math.round(mini.getBoundingClientRect().height),uses:mini.querySelectorAll('use').length,aria:mini.getAttribute('aria-hidden'),date:(mini.querySelector('.map-date')||{}).textContent||'',inFirstGroup:!!(grp&&grp.contains(mini))}:null,
      dir:document.documentElement.dir};
  })()`);
}
const MD = await (async () => { await go(1280, 1000, false, "zh"); return await c.ev("(function(){var d=new Date(Date.now()+3*3600*1000);function p(n){return (n<10?'0':'')+n;}return p(d.getUTCDate())+'.'+p(d.getUTCMonth()+1);})()"); })();

// 1280：P63 精简首屏
const D = await probe();
check("P9/P63 1280：大图 Hero/统计/标语隐藏，引导条显示，H1 与标题正常",
  D.art === "none" && D.stats === "none" && D.quote === "none" && D.guide === "flex" && D.navGuide && D.h1.includes("白俄罗斯活动日历"),
  JSON.stringify({ art: D.art, stats: D.stats, quote: D.quote, guide: D.guide, h1: D.h1 }));
check("P9/P63 1280：无横溢，hero 高度精简（<260），首张可见卡在首屏附近（<980）",
  D.docW <= D.innerW + 1 && D.heroBottom < 260 && D.cardTop < 980 && D.cards >= 640 && D.cards <= 730,
  JSON.stringify({ docW: D.docW, heroBottom: D.heroBottom, cardTop: D.cardTop, cards: D.cards }));
await c.shot(`${OUT}/p9_cdp_1280_zh_top.png`);

// 768 平板：仍无大图 Hero，地图徽章隐藏，首卡不被旧内容推远
await go(768, 900, false, "zh");
const T = await probe();
check("P9/P63 768：大图 Hero 仍隐藏、手机徽章隐藏、无横溢、首卡 <1050",
  T.art === "none" && T.mini && T.mini.disp === "none" && T.docW <= T.innerW + 1 && T.cardTop < 1050,
  JSON.stringify({ art: T.art, mini: T.mini && T.mini.disp, docW: T.docW, cardTop: T.cardTop }));

// 390：手机日期头地图徽章保留（88px、今天组、动态日期、不压字）
await go(390, 844, true, "zh");
const M = await probe();
check("P9 390：大图隐藏；今天日期头出现唯一 88px 地图徽章（含 use），日期=明斯克今天 · BY",
  M.art === "none" && M.mini && M.mini.disp === "flex" && M.mini.w === 88 && M.mini.h === 88 && M.mini.uses >= 15 && M.mini.aria === "true" && M.mini.inFirstGroup && M.mini.date === MD + " · BY",
  JSON.stringify({ art: M.art, mini: M.mini, MD }));
check("P9 390：无横溢；首张可见卡 <1100（P63 引导/精简区后），动态卡数 640–730（跨年 699）",
  M.docW <= M.innerW + 1 && M.cardTop < 1100 && M.cards >= 640 && M.cards <= 730, JSON.stringify({ docW: M.docW, cardTop: M.cardTop, cards: M.cards }));
await c.shot(`${OUT}/p9_cdp_390_zh_top.png`);

// 320 阿拉伯语 RTL：56px 徽章，无横溢，首卡 <1300
await go(320, 640, true, "ar");
const A = await probe();
check("P9 320 阿拉伯语 RTL：56px 地图徽章可见、无横溢、日期动态、首卡可见",
  A.dir === "rtl" && A.mini && A.mini.disp === "flex" && A.mini.w === 56 && A.mini.h === 56 && A.mini.date === MD + " · BY" && A.docW <= A.innerW + 1 && A.cards >= 640 && A.cards <= 730,
  JSON.stringify({ dir: A.dir, mini: A.mini, docW: A.docW, cardTop: A.cardTop }));
await c.shot(`${OUT}/p9_cdp_320_ar_top.png`);

// 今日筛选重渲染：仍恰好 1 个徽章且在今天组
await go(390, 844, true, "zh");
await c.ev("document.querySelector('.qchip[data-qk=\"today\"]').click(); true"); await sleep(650);
const F = await c.ev("(function(){var m=document.querySelectorAll('.day-map-mini');return {n:m.length,grp:m[0]?m[0].closest('.day-group').getAttribute('data-date'):'',cards:document.querySelectorAll('#list .card').length};})()");
check("P9 今天筛选重渲染：仍恰好 1 个徽章、位于今天组、有结果", F.n === 1 && F.grp === (await c.ev("(function(){var m=document.querySelector('.day-map-mini');return m.closest('.day-group').getAttribute('data-date');})()")) && F.cards > 0, JSON.stringify(F));

check("P9 全程无 JS 运行时异常", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p63_audit/cdp_p9_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
c.ws.close();
process.exit(passed === results.length ? 0 : 1);
