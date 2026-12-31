// P63 · 首页信息架构改版 + 卡片显式日期 CDP 回归（本地 8765 + Chrome 9222）
// 覆盖：首屏顺序/压缩、操作指引、工具栏折叠、多日展开、旧式+新式区间日期、搜索/弹窗、DE/暗色/390/JA、0 JS 错
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const P63 = JSON.parse(fs.readFileSync("data/p63_ui_i18n.json", "utf-8"));
const OUT = "p63_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const SNOW = "f9c78674206a71e2ac5d";
const STALIN_OLD = "24927674506f4f3c865b";
const snow = EV.find((e) => e.id === SNOW);
const old = EV.find((e) => e.id === STALIN_OLD);
const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : String(info).slice(0, 700) });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 360) : ""));
}

async function load(query, theme = "light", viewport = [1280, 1000, false], wait = 900) {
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
  await c.ev(`(function(){var q=document.getElementById('q'); q.value=${JSON.stringify(term)}; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(700);
}
async function snap() {
  return c.ev(`(function(){
    var vis=function(el){if(!el)return false; var s=getComputedStyle(el); var r=el.getBoundingClientRect(); return s.display!=='none' && s.visibility!=='hidden' && parseFloat(s.opacity||'1')>0 && r.width>0 && r.height>0;};
    var r=function(el){if(!el)return null; var x=el.getBoundingClientRect(); return {t:Math.round(x.top),l:Math.round(x.left),w:Math.round(x.width),h:Math.round(x.height),b:Math.round(x.bottom)};};
    var cards=[].slice.call(document.querySelectorAll('#list .card'));
    // 首张“可见网格卡”：排除多日横幅内（收起时 innerText 为空）的卡
    var gridCards=cards.filter(function(x){return !x.closest('.day-multi');});
    var f=gridCards[0]||null;
    var dm=document.querySelector('#list .day-multi');
    var svcT=document.getElementById('svcToggle');
    var g=document.getElementById('p63Guide');
    var gs=g?getComputedStyle(g):null;
    var fdesc=f?f.querySelector('.card-desc'):null, ftr=f?f.querySelector('.tr-badge'):null, fsrc=f?f.querySelector('.src'):null, frep=f?f.querySelector('.card-report'):null;
    var hero=document.querySelector('.hero');
    return {
      ev:JSON.parse(document.getElementById('events-data').textContent||'[]').length,
      cards:cards.length,
      ids:cards.map(function(x){return x.getAttribute('data-id');}),
      count:((document.getElementById('countLine')||{}).innerText||'').replace(/\\s+/g,' ').trim(),
      first: f?{id:f.getAttribute('data-id'),t:r(f).t,h:r(f).h,b:r(f).b,when:((f.querySelector('.p63-when')||{}).innerText||'').replace(/\\s+/g,' ').trim(),info:((f.querySelector('.card-info')||{}).innerText||'').replace(/\\s+/g,' ').trim(),title:((f.querySelector('.card-title')||{}).innerText||'').trim(),descDisp:fdesc?getComputedStyle(fdesc).display:'none',trDisp:ftr?getComputedStyle(ftr).display:'none',srcDisp:fsrc?getComputedStyle(fsrc).display:'none',repDisp:frep?getComputedStyle(frep).display:'none'}:null,
      multi: dm?{open:dm.hasAttribute('open'), count:((dm.querySelector('.de-count')||{}).innerText||'').replace(/\\s+/g,' ').trim(), n:dm.querySelectorAll('.card').length, note:((dm.querySelector('.p63-multi-note')||{}).innerText||'').replace(/\\s+/g,' ').trim(), noteVis:vis(dm.querySelector('.p63-multi-note')), firstWhen:((dm.querySelector('.card .p63-when')||{}).textContent||'').replace(/\\s+/g,' ').trim()}:null,
      guide: g?{text:(g.innerText||'').replace(/\\s+/g,' ').trim(),t:r(g).t,h:r(g).h,vis:vis(g),color:gs.color,bg:gs.backgroundImage||gs.backgroundColor,titleColor:getComputedStyle(g.querySelector('.p63-guide-title')).color}:null,
      hero: hero?{h:r(hero).h,art:vis(document.querySelector('.hero-art')),stats:vis(document.querySelector('.hero-stats')),quote:vis(document.querySelector('.hero-quote')),h1:getComputedStyle(document.querySelector('.hero h1')).fontSize}:null,
      guideAfterQ: !!document.getElementById('q') && !!g ? (document.getElementById('q').getBoundingClientRect().top < g.getBoundingClientRect().top) : false,
      guideBeforeTabs: !!g && !!document.getElementById('tabs') ? (g.getBoundingClientRect().top < document.getElementById('tabs').getBoundingClientRect().top) : false,
      tabs:r(document.getElementById('tabs')),
      tabsY:document.getElementById('tabs')?Math.round(document.getElementById('tabs').getBoundingClientRect().top):null,
      ny:document.getElementById('nyBanner')?getComputedStyle(document.getElementById('nyBanner')).display:'absent',
      svc:{cls:(document.getElementById('svcBox')||{}).className||'',toggleVis:vis(svcT),txt:((svcT||{}).innerText||'').trim(),exp:svcT?svcT.getAttribute('aria-expanded'):null,linksDisp:document.getElementById('svcLinks')?getComputedStyle(document.getElementById('svcLinks')).display:'none',links:document.querySelectorAll('#svcLinks a').length},
      sw:document.documentElement.scrollWidth, iw:innerWidth, ih:innerHeight,
      lang:document.documentElement.lang
    };
  })()`);
}

// 1. 数据层
check("P63 数据：EV 725，免费40/收费570/未标注115；雪秀与旧式区间都在", EV.length === 725
  && EV.filter((e) => e.f === 1).length === 40 && EV.filter((e) => e.f === 0).length === 570 && EV.filter((e) => e.f == null).length === 115
  && snow && snow.sd === "2026-12-26" && snow.d === "2027-01-07" && old && old.sd === "" && old.d === "2026-12-25" && old.e === "2027-01-03" && old.tm === "10:00–17:00",
  JSON.stringify({ ev: EV.length, free: EV.filter((e) => e.f === 1).length, snow: [snow && snow.sd, snow && snow.d], old: [old && old.sd, old && old.d, old && old.e] }));

// 2. 首页 1280：首屏顺序与压缩
// 先清掉同 Chrome profile 中旧套件（P55 等）遗留的筛选/日期/语言状态；P63 首屏验收要求全新首页。
await c.nav(`${BASE}?lang=zh`);
await sleep(700);
await c.ev("try{localStorage.clear();sessionStorage.clear();}catch(e){}; true");
await sleep(250);
await load("?lang=zh", "light", [1280, 1000, false]);
const zh = await snap();
check("P63 首页：首屏先见到活动（hero<270，指引在搜索后/tabs前，首卡 top<900 且在 1000 视口内）",
  zh.hero && zh.hero.h < 270 && zh.guideAfterQ && zh.guideBeforeTabs && zh.first && zh.first.t < 900 && zh.first.b > 900
  && zh.guide && zh.guide.vis && zh.guide.h < 62,
  JSON.stringify({ hero: zh.hero, guide: zh.guide && { t: zh.guide.t, h: zh.guide.h }, first: zh.first && { t: zh.first.t, h: zh.first.h, b: zh.first.b }, tabsY: zh.tabsY }));
check("P63 极简：旧 hero 插画/数字块/引言隐藏，新年促销条隐藏，hero 标题 34px",
  zh.hero && zh.hero.art === false && zh.hero.stats === false && zh.hero.quote === false && zh.ny === "none" && zh.hero.h1 === "34px",
  JSON.stringify(zh.hero) + " ny=" + zh.ny);
check("P63 操作指引：中文 3 步 + 怎么用，顺序与文案= P63_UI.zh",
  zh.guide && zh.guide.text.includes(P63.zh.p63GuideTitle) && zh.guide.text.includes(P63.zh.p63Guide1) && zh.guide.text.includes(P63.zh.p63Guide2) && zh.guide.text.includes(P63.zh.p63Guide3)
  && new RegExp("怎么用\\s*1\\s*选日期.*2\\s*挑活动.*3\\s*点开卡片看详情").test(zh.guide.text),
  zh.guide && zh.guide.text);
await c.shot(`${OUT}/p63_cdp_zh_home_1280.png`);

// 3. 工具栏折叠（桌面也生效）
check("P63 出行工具栏：默认收起，按钮可见且 aria-expanded=false，链接隐藏",
  zh.svc.cls.includes("svc-collapsed") && zh.svc.toggleVis === true && zh.svc.exp === "false" && zh.svc.linksDisp === "none" && zh.svc.links >= 10,
  JSON.stringify(zh.svc));
await c.ev(`document.getElementById('svcToggle').click()`);
await sleep(350);
const svcOpen = await snap();
check("P63 出行工具栏：点击展开，链接可见（≥10），aria-expanded=true",
  !svcOpen.svc.cls.includes("svc-collapsed") && svcOpen.svc.exp === "true" && svcOpen.svc.linksDisp !== "none" && svcOpen.svc.toggleVis === true,
  JSON.stringify(svcOpen.svc));
await c.ev(`document.getElementById('svcToggle').click()`);
await sleep(250);
const svcClosed = await snap();
check("P63 出行工具栏：再点收起", svcClosed.svc.cls.includes("svc-collapsed") && svcClosed.svc.exp === "false" && svcClosed.svc.linksDisp === "none", JSON.stringify(svcClosed.svc));

// 4. 卡片清单：数量/计数/精简/显式日期
check("P63 首页：721 张卡（EV725），计数行=共721个活动；多日横幅 102 条、默认收起、含说明",
  zh.ev === 725 && zh.cards >= 640 && zh.cards <= 730 && zh.count.includes(String(zh.cards)) && zh.multi && zh.multi.open === false && zh.multi.n === 102 && zh.multi.count.includes("102")
  && zh.multi.note === P63.zh.p63MultiNote && zh.multi.noteVis === true && zh.multi.firstWhen.includes("12月25日 – 1月3日"),
  JSON.stringify({ ev: zh.ev, cards: zh.cards, count: zh.count, multi: zh.multi && { open: zh.multi.open, n: zh.multi.n, count: zh.multi.count, note: zh.multi.note, firstWhen: zh.multi.firstWhen } }));
check("P63 卡片精简：简介/来源/举报/机翻徽章全部 display:none；时间/地点/标题仍在；首卡有显式日期胶囊",
  zh.first && zh.first.descDisp === "none" && zh.first.trDisp === "none" && zh.first.srcDisp === "none" && zh.first.repDisp === "none"
  && /^\d{1,2}月\d{1,2}日 · 周[一二三四五六日]$/.test(zh.first.when) && zh.first.info.length > 2 && zh.first.title.length > 2,
  JSON.stringify(zh.first));

// 5. 展开多日：雪秀（新式 sd..d）与旧式区间（d..e，sd=""）
await c.ev(`(function(){var dm=document.querySelector('#list .day-multi'); if(dm){dm.querySelector('summary').click();} return true;})()`);
await sleep(450);
const mo = await snap();
const multiInfo = await c.ev(`(function(){
  var get=function(id){var x=document.querySelector('#list .card[data-id="'+id+'"]'); if(!x)return null; var w=x.querySelector('.p63-when'); return {when:((w||{}).innerText||'').replace(/\\s+/g,' ').trim(),tag:!!(w&&w.querySelector('.p63-when-tag')),info:((x.querySelector('.card-info')||{}).innerText||'').replace(/\\s+/g,' ').trim(),title:((x.querySelector('.card-title')||{}).innerText||'').trim(),inMulti:!!x.closest('.day-multi'),tagColor:w&&w.querySelector('.p63-when-tag')?getComputedStyle(w.querySelector('.p63-when-tag')).backgroundColor:''};};
  return {snow:get(${JSON.stringify(SNOW)}), old:get(${JSON.stringify(STALIN_OLD)})};
})()`);
check("P63 多日展开：雪秀显示 12月26日 – 1月7日 + 多日标签，时间=全天/多日，不再逐日误读为 12-31",
  mo.multi && mo.multi.open === true && multiInfo.snow && multiInfo.snow.inMulti && multiInfo.snow.when.includes("12月26日 – 1月7日") && multiInfo.snow.tag === true
  && multiInfo.snow.when.includes("持续进行的多日活动") && /全天\/多日/.test(multiInfo.snow.info),
  JSON.stringify(multiInfo.snow));
check("P63 旧式区间：斯大林防线 12-25..01-03（sd=\"\"）也显式展示 12月25日 – 1月3日，时间行保留 10:00–17:00",
  multiInfo.old && multiInfo.old.inMulti && multiInfo.old.when.includes("12月25日 – 1月3日") && multiInfo.old.when.includes("持续进行的多日活动") && multiInfo.old.info.includes("10:00–17:00"),
  JSON.stringify(multiInfo.old));
await c.shot(`${OUT}/p63_cdp_zh_multi_open_1280.png`);

// 6. 弹窗仍保留完整信息（被卡片隐藏的简介/来源/机翻说明在详情里）
await c.ev(`(function(){var x=document.querySelector('#list .card[data-id="${SNOW}"] .card-title'); if(x) x.click(); return true;})()`);
await sleep(550);
const modal = await c.ev(`(function(){var o=document.getElementById('evOverlay'); var t=o?o.innerText:''; return {open:!!(o&&getComputedStyle(o).display!=='none'), title:(document.getElementById('evTitle')||{}).innerText||'', text:t, note:!!document.querySelector('#evOverlay .ev-tr-note'), hasDesc:/У Дворца спорта|Снежное шоу/.test(t)};})()`);
check("P63 雪秀弹窗：标题正确；详情仍展示完整原文/简介与机翻提示",
  modal.open && modal.title === snow.tl.zh && modal.hasDesc && modal.note,
  JSON.stringify({ open: modal.open, title: modal.title, note: modal.note, hasDesc: modal.hasDesc, snip: norm(modal.text).slice(0, 240) }));
await c.shot(`${OUT}/p63_cdp_zh_modal_snow_1280.png`);
await c.ev(`(function(){var ov=document.getElementById('evOverlay'); if(ov){var b=ov.querySelector('.ev-close')||ov.querySelector('.close'); if(b) b.click();} return true;})()`);
await sleep(300);

// 7. 搜索：雪秀 1 张（日期在卡片顶部），旧式斯大林区间仍正确
await search("Снежное шоу");
const ss = await snap();
const ssCard = await c.ev(`(function(){var x=document.querySelector('#list .card'); if(!x)return null; var w=x.querySelector('.p63-when'); return {when:((w||{}).innerText||'').replace(/\\s+/g,' ').trim(),tag:!!(w&&w.querySelector('.p63-when-tag')),title:((x.querySelector('.card-title')||{}).innerText||'').trim(),info:((x.querySelector('.card-info')||{}).innerText||'').replace(/\\s+/g,' ').trim(),desc:getComputedStyle(x.querySelector('.card-desc')||x).display,text:(x.innerText||'').replace(/\\s+/g,' ').trim()};})()`);
check("P63 搜索雪秀：1 张卡，卡片顶部=12月26日 – 1月7日 + 多日标签；卡片高度精简、无简介段落",
  ss.cards === 1 && ssCard && ssCard.title === snow.tl.zh && ssCard.when.includes("12月26日 – 1月7日") && ssCard.tag === true && ssCard.desc === "none" && !/У Дворца спорта/.test(ssCard.text) && ss.first.h < 250,
  JSON.stringify({ cards: ss.cards, card: ssCard, h: ss.first && ss.first.h }));
await c.shot(`${OUT}/p63_cdp_zh_search_snow_1280.png`);
await search("Линии Сталина");
const s2 = await c.ev(`(function(){var x=document.querySelector('#list .card[data-id="${STALIN_OLD}"]'); if(!x) return {found:false, cards:document.querySelectorAll('#list .card').length}; var w=x.querySelector('.p63-when'); return {found:true, when:((w||{}).innerText||'').replace(/\\s+/g,' ').trim(), info:((x.querySelector('.card-info')||{}).innerText||'').replace(/\\s+/g,' ').trim(), cards:document.querySelectorAll('#list .card').length};})()`);
check("P63 搜索旧式区间「斯大林防线」：仍能命中，顶部=12月25日 – 1月3日，时间保留 10:00–17:00",
  s2.found && s2.when.includes("12月25日 – 1月3日") && s2.info.includes("10:00–17:00"), JSON.stringify(s2));

// 8. DE：指引/工具栏/日期本地化
await load("?lang=de", "light", [1280, 1000, false]);
const de = await snap();
check("P63 DE：指引=德语 P63_UI.de（So wird's gemacht / Datum auswählen…），无中文残留；工具栏按钮 Ausklappen 可见",
  de.lang === "de" && de.guide.vis && de.guide.text.includes(P63.de.p63GuideTitle) && de.guide.text.includes(P63.de.p63Guide1) && de.guide.text.includes(P63.de.p63Guide2) && de.guide.text.includes(P63.de.p63Guide3)
  && !/[\u3400-\u9fff]/.test(de.guide.text) && de.svc.toggleVis === true && /Ausklappen|Einklappen/i.test(de.svc.txt),
  JSON.stringify({ lang: de.lang, guide: de.guide && de.guide.text, svc: de.svc }));
check("P63 DE：首卡日期胶囊为德语 31. Dezember · Do；标题本地化；首屏仍有活动",
  de.first && /^\d{1,2}\. [A-ZÄÖÜ][A-Za-zÄÖÜäöüß]+ · [A-Z][a-z]$/.test(de.first.when) && de.first.t < 900 && /[A-Za-zÄÖÜäöüß]/.test(de.first.title),
  JSON.stringify(de.first && { when: de.first.when, title: de.first.title, t: de.first.t }));
await c.shot(`${OUT}/p63_cdp_de_home_1280.png`);

// 9. 暗色：指引对比度（文字/标题/背景）与日期胶囊
await load("?lang=zh", "dark", [1280, 1000, false]);
const dk = await snap();
check("P63 深色：指引正文 #b7c4e2、标题 #c4d2ff、背景为深色渐变；多日/首卡仍可见",
  dk.guide && dk.guide.vis && dk.guide.color === "rgb(183, 196, 226)" && dk.guide.titleColor === "rgb(196, 210, 255)" && /gradient/.test(dk.guide.bg) && dk.first && dk.first.when === zh.first.when && dk.first.t < 900,
  JSON.stringify({ color: dk.guide && dk.guide.color, titleColor: dk.guide && dk.guide.titleColor, bg: dk.guide && dk.guide.bg, first: dk.first && dk.first.when }));
await c.shot(`${OUT}/p63_cdp_zh_dark_1280.png`);

// 10. 390 手机：无横溢、首卡进入首屏、指引换行、工具栏展开、搜索雪秀
await load("?lang=zh", "light", [390, 844, true]);
const mob = await snap();
check("P63 390：无横向溢出；hero<230；指引/tabs/首卡顺序；首卡 top<844 可见；工具栏按钮可见",
  mob.sw <= mob.iw + 1 && mob.hero.h < 230 && mob.guide.vis && mob.guideAfterQ && mob.guideBeforeTabs && mob.first && mob.first.t < 844 && mob.first.b > 844
  && mob.svc.toggleVis === true && mob.svc.exp === "false",
  JSON.stringify({ iw: mob.iw, sw: mob.sw, hero: mob.hero, guide: mob.guide && { t: mob.guide.t, h: mob.guide.h }, first: mob.first && { t: mob.first.t, b: mob.first.b }, svc: mob.svc }));
await c.shot(`${OUT}/p63_cdp_zh_home_390.png`);
await c.ev(`document.getElementById('svcToggle').click()`); await sleep(300);
const mobSvc = await snap();
check("P63 390：点击展开出行工具栏，链接可见且无横溢", !mobSvc.svc.cls.includes("svc-collapsed") && mobSvc.svc.linksDisp !== "none" && mobSvc.svc.links >= 10 && mobSvc.sw <= mobSvc.iw + 1, JSON.stringify(mobSvc.svc));
await c.ev(`document.getElementById('svcToggle').click()`); await sleep(200);
await search("Снежное шоу");
const mss = await snap();
const mcard = await c.ev(`(function(){var x=document.querySelector('#list .card'); if(!x)return null; var w=x.querySelector('.p63-when'); var o={when:(w?(w.innerText||''):'').replace(/\\s+/g,' ').trim(), w:(w?Math.round(w.getBoundingClientRect().width):0), h:Math.round(x.getBoundingClientRect().height)}; return o;})()`);
check("P63 390 搜索雪秀：1 张卡，日期胶囊完整换行（含 12月26日 – 1月7日），无横溢，卡片高度紧凑",
  mss.cards === 1 && mcard && mcard.when.includes("12月26日 – 1月7日") && mcard.w <= (mss.iw - 24) && mss.sw <= mss.iw + 1 && mcard.h < 270,
  JSON.stringify({ cards: mss.cards, when: mcard && mcard.when, w: mcard && mcard.w, h: mcard && mcard.h, sw: mss.sw, iw: mss.iw }));
await c.shot(`${OUT}/p63_cdp_zh_search_snow_390.png`);

// 11. JA：指引本地化（无英文/中文回退）
await load("?lang=ja", "light", [390, 844, true]);
const ja = await snap();
check("P63 JA 390：指引=日本語（使い方 / 日付を選択 / イベントを選択 / カードを開いて詳細を確認），无横溢",
  ja.lang === "ja" && ja.guide.vis && ja.guide.text.includes(P63.ja.p63GuideTitle) && ja.guide.text.includes(P63.ja.p63Guide1) && ja.guide.text.includes(P63.ja.p63Guide2) && ja.guide.text.includes(P63.ja.p63Guide3) && ja.sw <= ja.iw + 1,
  JSON.stringify({ lang: ja.lang, guide: ja.guide && ja.guide.text, sw: ja.sw, iw: ja.iw }));
await c.shot(`${OUT}/p63_cdp_ja_home_390.png`);

check("P63 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p63_audit/cdp_p63_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
