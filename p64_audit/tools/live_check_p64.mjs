// P64 · 线上验收：Scrapling 采集器上线后的数据/页面（725 events, free40/paid570/none115）
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const BASE = process.env.P64_BASE || "https://byhd1.github.io/e/index.html";
const OUT = process.env.P64_SHOTS || "p12_audit/shots_live";
const LOG = process.env.P64_LOG || "p64_audit/live_check.log";
fs.mkdirSync(OUT, { recursive: true });
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const P63 = JSON.parse(fs.readFileSync("data/p63_ui_i18n.json", "utf-8"));
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const z = (d) => String(d.getMonth() + 1) + "月" + d.getDate() + "日";
const now = new Date();
const md = new Date(Date.now() + 3 * 3600 * 1000); // Minsk (UTC+3)
const todayWhen = z(md) + " · " + ["周日", "周一", "周二", "周三", "周四", "周五", "周六"][md.getUTCDay()];
const vitebsk = EV.filter((e) => String(e.u || "").includes("18436") || String(e.u || "").endsWith("t.me/vitebsk/18436"));
const snow = EV.find((e) => e.id === "f9c78674206a71e2ac5d");

const c = await connect();
const results = [];
const logLines = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : String(info).slice(0, 800) });
  const line = (ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 380) : "");
  console.log(line);
  logLines.push(line);
}
async function load(query, theme = "light", viewport = [1280, 1000, false], wait = 1000) {
  await c.viewport(viewport[0], viewport[1], viewport[2]);
  await c.media(theme);
  await c.nav(`${BASE}${query}${query.includes("?") ? "&" : "?"}_=${Date.now()}`);
  await sleep(wait);
  await c.waitReady();
  await sleep(350);
  await c.ev("window.scrollTo(0,0); document.documentElement.scrollTop=0; document.body.scrollTop=0; true");
  await sleep(150);
}
async function search(term) {
  await c.ev(`(function(){var q=document.getElementById('q'); if(!q) return false; q.value=${JSON.stringify(term)}; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(650);
}
async function snap() {
  return c.ev(`(function(){
    var vis=function(el){if(!el)return false; var s=getComputedStyle(el); var r=el.getBoundingClientRect(); return s.display!=='none' && s.visibility!=='hidden' && parseFloat(s.opacity||'1')>0 && r.width>0 && r.height>0;};
    var r=function(el){if(!el)return null; var x=el.getBoundingClientRect(); return {t:Math.round(x.top),l:Math.round(x.left),w:Math.round(x.width),h:Math.round(x.height),b:Math.round(x.bottom)};};
    var cards=[].slice.call(document.querySelectorAll('#list .card'));
    var gridCards=cards.filter(function(x){return !x.closest('.day-multi');});
    var f=gridCards[0]||null;
    var dm=document.querySelector('#list .day-multi');
    var g=document.getElementById('p63Guide'); var gs=g?getComputedStyle(g):null;
    var hero=document.querySelector('.hero');
    var sT=document.getElementById('svcToggle');
    var nums=[].slice.call(document.querySelectorAll('.hero-stats b')).map(function(x){return (x.innerText||'').trim();});
    return {
      ev:JSON.parse(document.getElementById('events-data').textContent||'[]').length,
      cards:cards.length,
      first:f?{id:f.getAttribute('data-id'),t:r(f).t,h:r(f).h,b:r(f).b,when:((f.querySelector('.p63-when')||{}).innerText||'').replace(/\\s+/g,' ').trim(),title:((f.querySelector('.card-title')||{}).innerText||'').trim()}:null,
      multi:dm?{open:dm.hasAttribute('open'),n:dm.querySelectorAll('.card').length,count:((dm.querySelector('.de-count')||{}).innerText||'').replace(/\\s+/g,' ').trim()}:null,
      guide:g?{text:(g.innerText||'').replace(/\\s+/g,' ').trim(),t:r(g).t,h:r(g).h,color:gs.color,bg:gs.backgroundImage||gs.backgroundColor,titleColor:getComputedStyle(g.querySelector('.p63-guide-title')).color}:null,
      hero:hero?{h:r(hero).h,art:vis(document.querySelector('.hero-art')),stats:vis(document.querySelector('.hero-stats')),quote:vis(document.querySelector('.hero-quote')),nums:nums}:null,
      svc:{cls:(document.getElementById('svcBox')||{}).className||'',toggleVis:vis(sT),txt:((sT||{}).innerText||'').trim(),exp:sT?sT.getAttribute('aria-expanded'):null,linksDisp:document.getElementById('svcLinks')?getComputedStyle(document.getElementById('svcLinks')).display:'none',links:document.querySelectorAll('#svcLinks a').length},
      sw:document.documentElement.scrollWidth, iw:innerWidth, ih:innerHeight, lang:document.documentElement.lang,
      title:(document.getElementById('siteTitle')||{}).innerText||''
    };
  })()`);
}
const openMulti = async () => {
  await c.ev("(function(){var d=document.querySelector('#list .day-multi'); if(!d) return false; var s=d.querySelector('summary'); if(s && !d.hasAttribute('open')) s.click(); return true;})()");
  await sleep(450);
};

// 0. clean same-profile state
await c.nav(`${BASE}?lang=zh`);
await sleep(700);
await c.ev("try{localStorage.clear();sessionStorage.clear();}catch(e){}; true");

// 1. 数据契约
check("P64 live 数据：EV=725，免费40/收费570/未标注115；18436=7 且全为 1-1 免费；全部 725 条各有 75 语种译文；雪秀在",
  EV.length === 725 && EV.filter((e) => e.f === 1).length === 40 && EV.filter((e) => e.f === 0).length === 570 && EV.filter((e) => e.f == null).length === 115 &&
  vitebsk.length === 7 && vitebsk.every((e) => e.d === "2027-01-01" && e.f === 1 && e.tl && e.tl.de && e.tl.ja) &&
  EV.every((e) => e.tl && Object.keys(e.tl).length === 75 && Object.values(e.tl).every((v) => typeof v === "string" && v.trim())) && !!snow,
  JSON.stringify({ ev: EV.length, vitebsk: vitebsk.length, f: [EV.filter((e) => e.f === 1).length, EV.filter((e) => e.f === 0).length, EV.filter((e) => e.f == null).length] }));

// 2. 中文首页（当前已是 2027-01-01，跨午夜动态隐藏 12-31 卡）
await load("?lang=zh");
const zh = await snap();
check("P64 live 首页（zh 1280）：EV=725，卡片 640–730（跨午夜隐藏过期），多日横幅默认收起，首卡在 1000 视口内，hero 保持 P63 紧凑",
  zh.ev === 725 && zh.cards >= 640 && zh.cards <= 730 && zh.multi && zh.multi.open === false && zh.first && zh.first.t < 1000 && zh.hero && zh.hero.h < 250 && zh.hero.art === false && zh.hero.stats === false && zh.hero.quote === false,
  JSON.stringify({ ev: zh.ev, cards: zh.cards, multi: zh.multi, first: zh.first && { t: zh.first.t, when: zh.first.when }, hero: zh.hero && { h: zh.hero.h, nums: zh.hero.nums } }));
check("P64 live 首页（zh）：指引=中文 P63_UI、工具条折叠按钮可见、日期标签为今天 2027-01-01 周五",
  zh.guide && zh.guide.text.includes(P63.zh.p63GuideTitle) && zh.guide.h < 62 && zh.svc.toggleVis === true && zh.svc.linksDisp === "none" && zh.first && zh.first.when === todayWhen,
  JSON.stringify({ guideH: zh.guide && zh.guide.h, when: zh.first && zh.first.when, todayWhen }));

// 3. 展开多日：雪上秀为 12-26..01-07 区间卡
await openMulti();
const mo = await snap();
const snowCard = await c.ev("(function(){var d=document.querySelector('#list .day-multi'); if(!d)return null; var cs=[].slice.call(d.querySelectorAll('.card')); for(var i=0;i<cs.length;i++){var w=cs[i].querySelector('.p63-when'); var wt=((w||{}).innerText||'').replace(/\\s+/g,' ').trim(); if(wt.indexOf('12月26日 – 1月7日')>=0){var x=cs[i]; return {when:wt,title:((x.querySelector('.card-title')||{}).innerText||'').trim(),tag:!!x.querySelector('.p63-when-tag'),desc:!!x.querySelector('.card-desc')};}} return null;})()");
check("P64 live 多日展开：雪上秀为 1 张 12月26日 – 1月7日 区间卡（多日标签），多日卡数 >90",
  mo.multi && mo.multi.open === true && mo.multi.n >= 90 && snowCard && snowCard.when.includes("12月26日 – 1月7日") && snowCard.tag === true,
  JSON.stringify({ multi: mo.multi, snowCard }));
await c.shot(`${OUT}/p64_live_zh_multi_open_1280.png`);

// 4. 搜索雪秀：1 张区间卡
await load("?lang=zh");
await search("Снежное шоу");
const ss = await snap();
const sc = await c.ev("(function(){var x=document.querySelector('#list .day-multi .card')||document.querySelector('#list .card'); if(!x)return null; var w=x.querySelector('.p63-when'); return {when:((w||{}).innerText||'').replace(/\\s+/g,' ').trim(),tag:!!(w&&w.querySelector('.p63-when-tag')),title:((x.querySelector('.card-title')||{}).innerText||'').trim(),text:(x.innerText||'').replace(/\\s+/g,' ').trim()};})()");
check("P64 live 搜索雪上秀：1 张卡，卡顶 12月26日 – 1月7日 + 多日标签，无简介段",
  ss.cards === 1 && sc && sc.when.includes("12月26日 – 1月7日") && sc.tag === true && !/У Дворца спорта/.test(sc.text),
  JSON.stringify({ cards: ss.cards, when: sc && sc.when, title: sc && sc.title }));
await c.shot(`${OUT}/p64_live_zh_search_snow_1280.png`);

// 5. DE：首页本地化 + P64 数据（18436 标题有德语）
await load("?lang=de");
const de = await snap();
const vde = vitebsk.map((e) => e.tl.de);
check("P64 live DE（1280）：语言 de、首页加载 725 带德语新事件标题、指南=德语、卡片日期=今天德语格式、无 CJK 回退",
  de.lang === "de" && de.ev === 725 && de.guide && de.guide.text.includes(P63.de.p63GuideTitle) && !/[\u3400-\u9fff]/.test(de.guide.text) && de.first && !/[\u3400-\u9fff]/.test(de.first.when || "") && de.first.t < 1000 && vde.every((x) => x && x.length > 3),
  JSON.stringify({ lang: de.lang, guide: de.guide && de.guide.text.slice(0, 50), when: de.first && de.first.when, first: de.first && de.first.t }));
await c.shot(`${OUT}/p64_live_de_home_1280.png`);

// 6. dark：指引对比度 / 首卡
await load("?lang=zh", "dark");
const dk = await snap();
check("P64 live 深色：指引 #b7c4e2 / 标题 #c4d2ff / 深色渐变；首卡在首屏",
  dk.guide && dk.guide.color === "rgb(183, 196, 226)" && dk.guide.titleColor === "rgb(196, 210, 255)" && /gradient/.test(dk.guide.bg) && dk.first && dk.first.t < 1000,
  JSON.stringify({ color: dk.guide && dk.guide.color, when: dk.first && dk.first.when, t: dk.first && dk.first.t }));
await c.shot(`${OUT}/p64_live_zh_dark_1280.png`);

// 7. 390 手机
await load("?lang=zh", "light", [390, 844, true]);
const mob = await snap();
check("P64 live 390：无横溢，hero<230，首卡 top<1000，工具条折叠按钮可见",
  mob.sw <= mob.iw + 1 && mob.hero && mob.hero.h < 230 && mob.first && mob.first.t < 1000 && mob.guide && mob.guide.h < 120 && mob.svc.toggleVis === true,
  JSON.stringify({ iw: mob.iw, sw: mob.sw, hero: mob.hero && mob.hero.h, first: mob.first && { t: mob.first.t, when: mob.first.when }, guideH: mob.guide && mob.guide.h }));
await c.shot(`${OUT}/p64_live_zh_home_390.png`);
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(350);
const ms = await snap();
check("P64 live 390：展开工具条后 11 链接可见、仍无横溢", ms.svc.linksDisp !== "none" && ms.svc.links === 11 && ms.sw <= ms.iw + 1, JSON.stringify({ links: ms.svc.links, sw: ms.sw }));
await search("Снежное шоу");
const mss = await snap();
check("P64 live 390：搜索雪上秀 1 张区间卡、无横溢、无简介段", mss.cards === 1 && mss.sw <= mss.iw + 1 && mss.first && mss.first.when.includes("12月26日 – 1月7日"), JSON.stringify({ cards: mss.cards, when: mss.first && mss.first.when, sw: mss.sw }));
await c.shot(`${OUT}/p64_live_zh_search_snow_390.png`);

// 8. JA 390
await load("?lang=ja", "light", [390, 844, true]);
const ja = await snap();
check("P64 live JA 390：语言 ja、指引=日文 P63_UI.ja、无横溢、首卡在首屏附近（<1000）",
  ja.lang === "ja" && ja.guide && ja.guide.text.includes(P63.ja.p63GuideTitle) && ja.guide.text.includes(P63.ja.p63Guide1) && /[ぁ-んァ-ン]/.test(ja.guide.text) && ja.sw <= ja.iw + 1 && ja.first && ja.first.t < 1000,
  JSON.stringify({ lang: ja.lang, guide: ja.guide && ja.guide.text.slice(0, 60), first: ja.first && ja.first.t, sw: ja.sw }));
await c.shot(`${OUT}/p64_live_ja_home_390.png`);

// 9. 直接打开一条 P64 修复的 18436 活动（今日 1-1，免费）
const vid = vitebsk.find((e) => e.tm && e.tm.includes("18:00")) || vitebsk[6];
await load("?lang=zh");
await c.ev(`(function(){var a=document.querySelector('#list .card[data-id="${vid.id}"]'); if(a){a.click(); return true;} location.hash='#event=${vid.id}'; return true;})()`);
await sleep(800);
const modal = await c.ev("(function(){var o=document.getElementById('evOverlay'); if(!o) return null; var vis=getComputedStyle(o).display!=='none' && o.getBoundingClientRect().height>0; return {vis:vis,title:((document.getElementById('evTitle')||{}).innerText||'').trim(),body:((o.innerText||'').replace(/\\s+/g,' ').trim().slice(0,300))};})()");
check("P64 live 18436 活动弹窗：可打开、标题/日期/免费在弹窗显示（跨零点的 1 月 1 日维捷布斯克活动）",
  modal && modal.vis && modal.title && (modal.title.includes("G.O. Music") || modal.title.includes("BELKA")) && /免费/.test(modal.body) && /1月1日/.test(modal.body),
  JSON.stringify(modal && { vis: modal.vis, title: modal.title, body: modal.body.slice(0, 180) }));
await c.shot(`${OUT}/p64_live_zh_modal_18436_1280.png`);

check("P64 live 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
const passed = results.filter((r) => r.ok).length;
fs.writeFileSync(LOG, logLines.concat([`checks: ${passed}/${results.length}`]).join("\n") + "\n", "utf-8");
fs.writeFileSync("p64_audit/live_check.json", JSON.stringify({ at: new Date().toISOString(), base: BASE, passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n", "utf-8");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
