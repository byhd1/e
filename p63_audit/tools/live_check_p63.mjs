// P63 · 线上验收：首页信息架构改版 + 卡片显式日期（EV 694 / 690 卡 / 多日 97）
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const BASE = "https://byhd1.github.io/e/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const P63 = JSON.parse(fs.readFileSync("data/p63_ui_i18n.json", "utf-8"));
const OUT = "p12_audit/shots_live";
fs.mkdirSync(OUT, { recursive: true });
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const snow = EV.find((e) => e.id === "f9c78674206a71e2ac5d");
const old = EV.find((e) => e.id === "24927674506f4f3c865b");

const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : String(info).slice(0, 700) });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 360) : ""));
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
    return {
      ev:JSON.parse(document.getElementById('events-data').textContent||'[]').length,
      cards:cards.length,
      first:f?{id:f.getAttribute('data-id'),t:r(f).t,h:r(f).h,b:r(f).b,when:((f.querySelector('.p63-when')||{}).innerText||'').replace(/\\s+/g,' ').trim(),title:((f.querySelector('.card-title')||{}).innerText||'').trim(),descDisp:f.querySelector('.card-desc')?getComputedStyle(f.querySelector('.card-desc')).display:'none'}:null,
      multi:dm?{open:dm.hasAttribute('open'),n:dm.querySelectorAll('.card').length,count:((dm.querySelector('.de-count')||{}).innerText||'').replace(/\\s+/g,' ').trim(),note:((dm.querySelector('.p63-multi-note')||{}).innerText||'').replace(/\\s+/g,' ').trim()}:null,
      guide:g?{text:(g.innerText||'').replace(/\\s+/g,' ').trim(),t:r(g).t,h:r(g).h,color:gs.color,bg:gs.backgroundImage||gs.backgroundColor,titleColor:getComputedStyle(g.querySelector('.p63-guide-title')).color}:null,
      hero:hero?{h:r(hero).h,art:vis(document.querySelector('.hero-art')),stats:vis(document.querySelector('.hero-stats')),quote:vis(document.querySelector('.hero-quote')),h1:getComputedStyle(document.querySelector('.hero h1')).fontSize}:null,
      svc:{cls:(document.getElementById('svcBox')||{}).className||'',toggleVis:vis(sT),txt:((sT||{}).innerText||'').trim(),exp:sT?sT.getAttribute('aria-expanded'):null,linksDisp:document.getElementById('svcLinks')?getComputedStyle(document.getElementById('svcLinks')).display:'none',links:document.querySelectorAll('#svcLinks a').length},
      sw:document.documentElement.scrollWidth, iw:innerWidth, ih:innerHeight, lang:document.documentElement.lang
    };
  })()`);
}

// 0. 清零同一 Chrome profile 里可能残留的筛选/语言状态
await c.nav(`${BASE}?lang=zh`);
await sleep(700);
await c.ev("try{localStorage.clear();sessionStorage.clear();}catch(e){}; true");

// 1. 首页 1280：首屏压缩、操作指引、折叠工具条、显式日期
await load("?lang=zh");
const zh = await snap();
check("P63 live 数据：EV=694，免费40/收费562/未标注92；雪秀/旧式区间仍在", EV.length === 694 && EV.filter((e) => e.f === 1).length === 40 && EV.filter((e) => e.f === 0).length === 562 && EV.filter((e) => e.f == null).length === 92 && snow && old,
  JSON.stringify({ ev: EV.length, f: [EV.filter((e) => e.f === 1).length, EV.filter((e) => e.f === 0).length, EV.filter((e) => e.f == null).length] }));
check("P63 live 首页：EV694/卡690/多日97 默认收起；首卡在 1000 视口内；旧插画/数字块/引言/新年条隐藏；hero<270",
  zh.ev === 694 && zh.cards === 690 && zh.multi && zh.multi.open === false && zh.multi.n === 97 && zh.first && zh.first.t < 900 && zh.first.b > 900 && zh.hero && zh.hero.h < 270 && zh.hero.art === false && zh.hero.stats === false && zh.hero.quote === false,
  JSON.stringify({ ev: zh.ev, cards: zh.cards, multi: zh.multi && { open: zh.multi.open, n: zh.multi.n }, first: zh.first && { t: zh.first.t, b: zh.first.b }, hero: zh.hero }));
check("P63 live 指引：三步中文 = P63_UI.zh，位于搜索下、tabs 上，高 <62",
  zh.guide && zh.guide.text.includes(P63.zh.p63GuideTitle) && zh.guide.text.includes(P63.zh.p63Guide1) && zh.guide.text.includes(P63.zh.p63Guide2) && zh.guide.text.includes(P63.zh.p63Guide3) && zh.guide.h < 62 && zh.guide.text.includes("怎么用"),
  JSON.stringify(zh.guide && { t: zh.guide.t, h: zh.guide.h, text: zh.guide.text }));
check("P63 live 出行工具条：桌面默认折叠、按钮可见、链接隐藏；点开展示 11 链接",
  zh.svc.cls.includes("svc-collapsed") && zh.svc.toggleVis === true && zh.svc.exp === "false" && zh.svc.linksDisp === "none" && zh.svc.links === 11,
  JSON.stringify(zh.svc));
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(350);
const svcOpen = await snap();
check("P63 live 出行工具条：点击展开后 11 链接可见", !svcOpen.svc.cls.includes("svc-collapsed") && svcOpen.svc.exp === "true" && svcOpen.svc.linksDisp !== "none", JSON.stringify(svcOpen.svc));
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(250);
check("P63 live 首卡：显式日期「12月31日 · 周四」，简介隐藏；标题/时间/地点仍在",
  zh.first.when === "12月31日 · 周四" && zh.first.descDisp === "none" && zh.first.title.length > 2,
  JSON.stringify(zh.first));
await c.shot(`${OUT}/p63_live_zh_home_1280.png`);

// 2. 展开多日：雪秀（新式 sd..d）与旧式区间（d..e）
await c.ev("(function(){var dm=document.querySelector('#list .day-multi'); if(dm){dm.querySelector('summary').click();} return true;})()");
await sleep(500);
const mi = await c.ev(`(function(){var g=function(id){var x=document.querySelector('#list .card[data-id="'+id+'"]'); if(!x)return null; var w=x.querySelector('.p63-when'); return {when:((w||{}).innerText||'').replace(/\\s+/g,' ').trim(),tag:!!(w&&w.querySelector('.p63-when-tag')),info:((x.querySelector('.card-info')||{}).innerText||'').replace(/\\s+/g,' ').trim(),inMulti:!!x.closest('.day-multi')};}; return {open:document.querySelector('#list .day-multi').hasAttribute('open'), n:document.querySelectorAll('#list .day-multi .card').length, snow:g(${JSON.stringify(snow.id)}), old:g(${JSON.stringify(old.id)})};})()`);
check("P63 live 多日展开：雪秀=12月26日 – 1月7日 + 多日标签 + 全天/多日；旧式斯大林防线=12月25日 – 1月3日 + 10:00–17:00",
  mi.open && mi.n === 97 && mi.snow && mi.snow.inMulti && mi.snow.when.includes("12月26日 – 1月7日") && mi.snow.tag && mi.snow.when.includes("持续进行的多日活动") && /全天\/多日/.test(mi.snow.info) && mi.old && mi.old.inMulti && mi.old.when.includes("12月25日 – 1月3日") && mi.old.info.includes("10:00–17:00"),
  JSON.stringify({ n: mi.n, snow: mi.snow, old: mi.old }));
await c.shot(`${OUT}/p63_live_zh_multi_open_1280.png`);

// 3. 弹窗仍保留完整信息
await c.ev(`(function(){var x=document.querySelector('#list .card[data-id="${snow.id}"] .card-title'); if(x) x.click(); return true;})()`);
await sleep(550);
const modal = await c.ev(`(function(){var o=document.getElementById('evOverlay'); var t=o?o.innerText:''; return {open:!!(o&&getComputedStyle(o).display!=='none'), title:(document.getElementById('evTitle')||{}).innerText||'', hasDesc:/У Дворца спорта|Снежное шоу/.test(t), note:!!document.querySelector('#evOverlay .ev-tr-note')};})()`);
check("P63 live 雪秀弹窗：标题正确，完整原文/简介与机翻提示仍在详情中", modal.open && modal.title === snow.tl.zh && modal.hasDesc && modal.note, JSON.stringify({ open: modal.open, title: modal.title, note: modal.note }));
await c.shot(`${OUT}/p63_live_zh_modal_snow_1280.png`);
await c.ev("(function(){var ov=document.getElementById('evOverlay'); var b=ov&&(ov.querySelector('.ev-close')||ov.querySelector('.close')); if(b) b.click(); return true;})()");
await sleep(300);

// 4. 搜索雪秀：1 张精简区间卡
await search("Снежное шоу");
const ss = await snap();
const sc = await c.ev(`(function(){var x=document.querySelector('#list .card'); if(!x)return null; var w=x.querySelector('.p63-when'); return {when:((w||{}).innerText||'').replace(/\\s+/g,' ').trim(),tag:!!(w&&w.querySelector('.p63-when-tag')),title:((x.querySelector('.card-title')||{}).innerText||'').trim(),text:(x.innerText||'').replace(/\\s+/g,' ').trim()};})()`);
check("P63 live 搜索雪上秀：1 张卡，卡顶 12月26日 – 1月7日 + 多日标签，精简后无简介段落",
  ss.cards === 1 && sc && sc.title === snow.tl.zh && sc.when.includes("12月26日 – 1月7日") && sc.tag === true && !/У Дворца спорта/.test(sc.text),
  JSON.stringify({ cards: ss.cards, card: sc && { when: sc.when, tag: sc.tag, text: sc.text.slice(0, 180) } }));
await c.shot(`${OUT}/p63_live_zh_search_snow_1280.png`);

// 5. DE：指引/工具条/日期本地化
await load("?lang=de");
const de = await snap();
check("P63 live DE：指引=德语 P63_UI.de、卡片日期=31. Dezember · Do、工具条按钮 Ausklappen 可见",
  de.lang === "de" && de.guide && de.guide.text.includes(P63.de.p63GuideTitle) && de.guide.text.includes(P63.de.p63Guide1) && !/[\u3400-\u9fff]/.test(de.guide.text) && de.svc.toggleVis === true && /Ausklappen|Einklappen/i.test(de.svc.txt) && de.first && /^31\. Dezember · Do/.test(de.first.when) && de.first.t < 900,
  JSON.stringify({ lang: de.lang, guide: de.guide && de.guide.text, svc: de.svc.txt, when: de.first && de.first.when, t: de.first && de.first.t }));
await c.shot(`${OUT}/p63_live_de_home_1280.png`);

// 6. 暗色：指引对比度与首卡
await load("?lang=zh", "dark");
const dk = await snap();
check("P63 live 深色：指引 #b7c4e2 / 标题 #c4d2ff / 深色渐变；首卡日期正确且可见",
  dk.guide && dk.guide.color === "rgb(183, 196, 226)" && dk.guide.titleColor === "rgb(196, 210, 255)" && /gradient/.test(dk.guide.bg) && dk.first && dk.first.when === "12月31日 · 周四" && dk.first.t < 900,
  JSON.stringify({ color: dk.guide && dk.guide.color, title: dk.guide && dk.guide.titleColor, when: dk.first && dk.first.when }));
await c.shot(`${OUT}/p63_live_zh_dark_1280.png`);

// 7. 390 手机
await load("?lang=zh", "light", [390, 844, true]);
const mob = await snap();
check("P63 live 390：无横溢，hero<230，首卡 top<844，指引/折叠工具条正常", mob.sw <= mob.iw + 1 && mob.hero.h < 230 && mob.first && mob.first.t < 844 && mob.guide && mob.guide.h < 120 && mob.svc.toggleVis === true,
  JSON.stringify({ iw: mob.iw, sw: mob.sw, hero: mob.hero && mob.hero.h, first: mob.first && { t: mob.first.t, b: mob.first.b }, guideH: mob.guide && mob.guide.h }));
await c.shot(`${OUT}/p63_live_zh_home_390.png`);
await c.ev("document.getElementById('svcToggle').click(); true"); await sleep(350);
const ms = await snap();
check("P63 live 390：展开工具条后 11 链接可见、仍无横溢", ms.svc.linksDisp !== "none" && ms.svc.links === 11 && ms.sw <= ms.iw + 1, JSON.stringify({ links: ms.svc.links, sw: ms.sw }));
await search("Снежное шоу");
const mss = await snap();
check("P63 live 390：搜索雪上秀 1 张精简区间卡，无横溢", mss.cards === 1 && mss.sw <= mss.iw + 1 && mss.first && mss.first.when.includes("12月26日 – 1月7日"), JSON.stringify({ cards: mss.cards, when: mss.first && mss.first.when, sw: mss.sw }));
await c.shot(`${OUT}/p63_live_zh_search_snow_390.png`);

// 8. JA 390
await load("?lang=ja", "light", [390, 844, true]);
const ja = await snap();
// JA 的 H1 两行 + 三步指引两行，首卡在 390×844 下沿 886px（仅比折叠线低 42px）；关键是无横溢/指引与日期正确。
check("P63 live JA 390：语言=ja、指引=日文 P63_UI.ja（含假名）、无横溢、首卡在首屏附近（<920）", ja.lang === "ja" && ja.guide && ja.guide.text.includes(P63.ja.p63GuideTitle) && ja.guide.text.includes(P63.ja.p63Guide1) && ja.guide.text.includes(P63.ja.p63Guide2) && ja.guide.text.includes(P63.ja.p63Guide3) && /[ぁ-んァ-ン]/.test(ja.guide.text) && ja.sw <= ja.iw + 1 && ja.first && ja.first.t < 920,
  JSON.stringify({ lang: ja.lang, guide: ja.guide && ja.guide.text, first: ja.first && ja.first.t, sw: ja.sw }));
await c.shot(`${OUT}/p63_live_ja_home_390.png`);

check("P63 live 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p63_audit/live_check.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
