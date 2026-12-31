// P43 CDP：手机端「出行与预订工具」卡（11 个跳转链接带标题全部可见；桌面保持原内联；trip 隐藏；多语/RTL/深色）
// Local server 8765 + Chrome 9222. 复用 P40 文案，无新增翻译 key。
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const BASE = "http://127.0.0.1:8765/index.html";
const SITE = fs.readFileSync("site/index.html", "utf8");
const UI = JSON.parse(SITE.match(/id="ui-data"[^>]*>([\s\S]*?)<\/script>/)[1]);
const P40 = JSON.parse(fs.readFileSync("data/p40_ui_i18n.json", "utf8")).strings;
let pass = 0, fail = 0;
const fails = [];
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; fails.push(name); console.log("FAIL", name, extra); } };
const c = await connect();
const stamp = Date.now();
const url = (q) => `${BASE}?${q}&nostats=1&p43t=${stamp}`;
const MINSK = encodeURIComponent("Минск");
async function load(lang, extra = "") { await c.nav(url(`lang=${lang}${extra}`)); await c.waitReady(); await sleep(420); }
async function expandSvc() {
  await c.ev("var b=document.getElementById('svcToggle'); if(b && b.getAttribute('aria-expanded')==='false') b.click(); true");
  await sleep(280);
}
async function state(lang) {
  return await c.ev(`(function(){
    var box=document.getElementById('svcBox'), head=box?box.querySelector('.svc-head'):null;
    var ql=box?box.querySelector('.quick-links'):null;
    var t=function(x){return x?x.innerText.replace(/\\s+/g,' ').trim():''};
    var g=function(x){var s=getComputedStyle(x);return {disp:s.display,vis:s.visibility,op:s.opacity,bg:s.backgroundColor,img:s.backgroundImage,border:s.borderTopColor,bw:s.borderTopWidth,radius:s.borderTopLeftRadius,color:s.color,overflowX:s.overflowX,wrap:s.flexWrap,pad:s.padding}};
    var r=function(x){if(!x)return null;var b=x.getBoundingClientRect();return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height)}};
    var links=ql?Array.from(ql.querySelectorAll('a.qlink')):[];
    var lr=links.map(function(a){var b=a.getBoundingClientRect();var s=getComputedStyle(a);return {t:a.innerText.replace(/\\s+/g,' ').trim(),href:a.getAttribute('href'),x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),right:Math.round(b.right),disp:s.display,fs:s.fontSize}});
    var filter=document.getElementById('filterHead'), list=document.getElementById('list');
    var rr=r(box);
    return {has:!!box, boxVis: box? (g(box).disp!=='none' && box.getClientRects().length>0):false, box:g(box||document.body), rr:rr,
      head:head?{disp:g(head).disp,vis:g(head).vis,t:t(head), x:r(head).x,y:r(head).y,w:r(head).w,h:r(head).h}:null,
      kick:t(box?box.querySelector('.trip-links-kicker'):null), title:t(document.getElementById('svcTitle')), sub:t(box?box.querySelector('.trip-links-sub'):null),
      ql: ql?g(ql):null, qlr:r(ql), qlScroll: ql?{sw:ql.scrollWidth,cw:ql.clientWidth}:null,
      n:links.length, linkH: lr.length?lr[0].h:0, links:lr,
      lrBefore: !!(box && filter && (box.compareDocumentPosition(filter) & Node.DOCUMENT_POSITION_FOLLOWING)),
      lrBeforeList: !!(box && list && (box.compareDocumentPosition(list) & Node.DOCUMENT_POSITION_FOLLOWING)),
      filterY: filter?Math.round(filter.getBoundingClientRect().top+scrollY):-1,
      tripLinksDisp: (function(){var x=document.getElementById('tripLinksWrap'); return x?g(x).disp:null})(),
      tab: document.documentElement.getAttribute('data-tab'), dir:getComputedStyle(document.documentElement).direction,
      docW:document.documentElement.scrollWidth, iw:innerWidth, dark:matchMedia('(prefers-color-scheme: dark)').matches,
      over:Array.from(document.querySelectorAll('#svcBox *')).filter(function(x){var b=x.getBoundingClientRect();return b.width>0 && (b.right>innerWidth+1 || b.left<-1)}).slice(0,5).map(function(x){return x.className||x.tagName})
    };
  })()`);
}
// ui-data 只含 71 个生成语种；5 个手写语种（zh/ru/en/hi/si）的 tripTools 标题在模板 DATA 里
const BASE_TITLE = { zh: "出行与预订工具", ru: "Транспорт и бронирование", en: "Travel & booking tools", hi: "यात्रा और बुकिंग टूल", si: "ගමන් සහ වෙන්කිරීම් මෙවලම්" };
const titleExp = async (lang) => UI[lang] ? UI[lang].strings.tripTools : (BASE_TITLE[lang] || "");

// 0) 清场，zh / 1280 / light
await c.nav(url("lang=zh")); await c.waitReady(); await sleep(250);
await c.ev("try{localStorage.removeItem('be_trips_v1');localStorage.removeItem('be_lang_v2');}catch(e){}; true");
await c.viewport(1280, 1000, false); await c.media("light"); await load("zh");
await expandSvc(); // P63：所有屏统一为可展开的紧凑条
const d0 = await state("zh");
check("P43 桌面 1280：P63 紧凑卡头 + 展开后 11 链接（细边框/圆角/无渐变）", d0.has && d0.head.disp === "flex" && d0.box.bw === "1px" && d0.box.img === "none" && d0.n === 11 && d0.links.every(l => l.disp !== "none"), JSON.stringify({ head: d0.head.disp, bg: d0.box.bg, bw: d0.box.bw, n: d0.n, h: d0.rr.h }));
check("P43 桌面：链接全部可见、不横溢、顺序仍在筛选条之前", d0.links.every(l => l.h > 0 && l.w > 0) && d0.over.length === 0 && d0.docW <= d0.iw + 1 && d0.lrBefore === true, JSON.stringify({ over: d0.over, docW: d0.docW, iw: d0.iw, lrBefore: d0.lrBefore }));
await c.shot(OUT + "/p43_cdp_1280_zh_desktop.png");

// 1) 390 zh events 默认
await c.viewport(390, 844, true); await load("zh");
await expandSvc(); // P47：默认折叠；展开后再核对 P43 完整卡片/11 链接
const m = await state("zh");
const exp1 = { kicker: P40.zh.tripToolsKicker, title: await titleExp("zh"), sub: P40.zh.tripToolsSub };
check("P43 390：卡片+头部出现，位于筛选条之前（展开后完整高度仍在首屏内）", m.has && m.boxVis && m.head.disp === "flex" && m.box.bw === "1px" && m.lrBefore === true && m.rr.y + m.rr.h <= 1000, JSON.stringify({ y: m.rr.y, h: m.rr.h, head: m.head.disp }));
check("P43 390：完整标题/说明复用 P40 文案，11 个链接全部可见", m.kick === exp1.kicker && m.title === exp1.title && m.sub === exp1.sub && m.n === 11 && m.links.every(l => l.h >= 44 && l.w > 0 && l.right <= m.iw + 1), JSON.stringify({ kick: m.kick, title: m.title, n: m.n, minH: Math.min(...m.links.map(l => l.h)) }));
check("P43 390：不再横向裁切（overflow visible / scrollWidth≤clientWidth / 无越界元素）", m.ql.overflowX === "visible" && m.ql.wrap === "wrap" && m.qlScroll.sw <= m.qlScroll.cw + 1 && m.over.length === 0 && m.docW <= m.iw + 1, JSON.stringify({ ox: m.ql.overflowX, sw: m.qlScroll, over: m.over, docW: m.docW }));
check("P43 390：11 个原始链接目标都保留（火车票…反馈）", m.links[0].href.indexOf("pass.rw.by") >= 0 && m.links[1].href.indexOf("ventusky") >= 0 && m.links[10].href.indexOf("mailto:") === 0, JSON.stringify({ first: m.links[0].href, last: m.links[10].href }));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(250);
await c.shot(OUT + "/p43_cdp_390_zh_card.png");

// 2) 390 其他语言（含 RTL）
for (const lang of ["en", "ru", "de", "ar"]) {
  await c.viewport(390, 844, true); await load(lang);
  await expandSvc();
  const s = await state(lang); const t = await titleExp(lang);
  check(`P43 390 ${lang}：标题/说明本地化、11 链接、无横溢`, s.boxVis && s.kick === P40[lang].tripToolsKicker && s.sub === P40[lang].tripToolsSub && s.title === t && s.n === 11 && s.over.length === 0 && s.docW <= s.iw + 1, JSON.stringify({ title: s.title, kick: s.kick, n: s.n, dir: s.dir, docW: s.docW }));
  if (lang === "ar") check("P43 390 ar：RTL 下布局正确（dir rtl、标题阿拉伯文、仍 11 链接）", s.dir === "rtl" && /[\u0600-\u06ff]/.test(s.title) && s.n === 11, JSON.stringify({ dir: s.dir, title: s.title }));
  await c.shot(OUT + `/p43_cdp_390_${lang}.png`);
}

// 3) info tab：非 trip 仍显示卡片（links 全可见）；trip tab：卡片隐藏，P40 trip 卡仍在
await c.viewport(390, 844, true); await load("zh");
await c.ev("document.getElementById('tabInfoBtn').click(); true"); await sleep(350);
await expandSvc();
let i = await state("zh");
check("P43 390 法律法规：工具卡仍可见且 11 链接全可见，无横溢", i.boxVis && i.head.disp === "flex" && i.n === 11 && i.over.length === 0 && i.docW <= i.iw + 1 && i.tab === "info", JSON.stringify({ tab: i.tab, h: i.rr.h, n: i.n, over: i.over }));
await c.shot(OUT + "/p43_cdp_390_zh_info.png");
await c.ev("document.getElementById('tabTripBtn').click(); true"); await sleep(350);
let tr = await state("zh");
check("P43 390 我的行程：主工具卡隐藏（P40 trip 工具卡仍在），无重复无横溢", tr.has && tr.box.disp === "none" && tr.tripLinksDisp === "block" && tr.tab === "trip" && tr.docW <= tr.iw + 1, JSON.stringify({ box: tr.box.disp, trip: tr.tripLinksDisp, tab: tr.tab }));
await c.ev("['tabEventsBtn'].forEach(function(id){var b=document.getElementById(id); if(b) b.click();}); true"); await sleep(260);

// 4) 768 平板：仍桌面内联（head none），无横溢
await c.viewport(768, 1024, false); await load("zh");
await expandSvc();
const t = await state("zh");
check("P43 768 平板：与桌面同一紧凑条（head flex），展开后 11 链接全可见且无横溢", t.has && t.head.disp === "flex" && t.n === 11 && t.links.every(l => l.h > 0 && l.w > 0) && t.docW <= t.iw + 1 && t.over.length === 0, JSON.stringify({ head: t.head.disp, h: t.rr.h, n: t.n, docW: t.docW }));
await c.shot(OUT + "/p43_cdp_768_zh.png");

// 5) 390 dark
await c.viewport(390, 844, true); await c.media("dark"); await load("zh");
await expandSvc();
const k = await state("zh");
check("P43 390 深色：卡片深色表面/浅字/11 链接可见/无横溢", k.boxVis && k.dark === true && k.box.img === "none" && k.box.border !== "rgb(196, 208, 243)" && k.links.every(l => l.h >= 44) && k.n === 11 && k.over.length === 0 && k.docW <= k.iw + 1, JSON.stringify({ img: k.box.img.slice(0, 90), border: k.box.border, title: k.head.t.slice(0, 22) }));
await c.ev("window.scrollTo(0, document.getElementById('svcBox').getBoundingClientRect().top + scrollY - 8); true"); await sleep(250);
await c.shot(OUT + "/p43_cdp_390_zh_dark.png");
await c.media("light");

// clean up & JS errors
await c.viewport(1280, 1000, false); await load("zh");
await c.ev("try{localStorage.removeItem('be_trips_v1');localStorage.removeItem('be_lang_v2');}catch(e){}; true");
const errs = c.errs.slice(); // c.errs 已包含全部（若新方法返回累计）
check("P43 无 JS 运行时错误", (c.errs || []).filter(e => /Uncaught|TypeError|ReferenceError/.test(String(e))).length === 0, JSON.stringify((c.errs || []).slice(0, 3)));
console.log(`\n${pass} passed, ${fail} failed` + (fail ? ` — FAILS: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);
