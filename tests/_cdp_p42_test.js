// P42 CDP：今日「持续进行的多日活动」醒目横幅（琥珀卡/图标/今日正在进行/数量/展开收起/≤4 自动展开）
// Local server 8765 + Chrome 9222. 不新增任何翻译 key（全部复用 P8/P35/P40 既有文案）。
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const BASE = "http://127.0.0.1:8765/index.html";
const SITE = fs.readFileSync("site/index.html", "utf8");
const uiM = SITE.match(/id="ui-data"[^>]*>([\s\S]*?)<\/script>/);
const UI = JSON.parse(uiM[1]);
const P63_UI = JSON.parse(SITE.match(/^\s*var P63_UI = (.+);$/m)[1]);
const BASE_STR = {
  zh: { nowOngoing: "正在进行", multiDayGroup: "持续进行的多日活动", multiDay: "全天/多日", tripToolsExpand: "展开", tripToolsCollapse: "收起" },
  en: { nowOngoing: "Happening now", multiDayGroup: "Multi-day events", multiDay: "All day / multi-day", tripToolsExpand: "Expand", tripToolsCollapse: "Collapse" },
  ru: { nowOngoing: "Сейчас идёт", multiDayGroup: "Длительные события", multiDay: "Весь день / несколько дней", tripToolsExpand: "Развернуть", tripToolsCollapse: "Свернуть" }
};
const S = (lang) => BASE_STR[lang] || UI[lang].strings;
const GOMEL = encodeURIComponent("Гомель");
let pass = 0, fail = 0;
const fails = [];
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; fails.push(name); console.log("FAIL", name, extra); } };
const c = await connect();
// P55：用固定时钟（明斯克 10:00）消除“临近午夜当日单日活动全结束后 P42 横幅按规则消失”的时点抖动。
const P42_FROZEN = Date.parse("2026-12-31T07:00:00Z"); // 明斯克 10:00：对齐 P63 2026-12-31 数据，今日多日 + live 同时存在
const p42Inj = await c.send("Page.addScriptToEvaluateOnNewDocument", { source: "(() => { const R=Date; const F=" + P42_FROZEN + "; class D extends R { constructor(...a){ if(a.length===0) super(F); else super(...a); } static now(){ return F; } } window.Date = D; })();" });
process.on("exit", () => { try { c.ws.send(JSON.stringify({ id: 999999, method: "Page.removeScriptToEvaluateOnNewDocument", params: { identifier: p42Inj.result.identifier } })); } catch (e) {} });
const errs0 = c.errs.length;
const stamp = Date.now();
const url = (q) => `${BASE}?${q}&nostats=1&p42t=${stamp}`;

await c.nav(url("lang=zh")); await c.waitReady(); await sleep(250);
await c.ev("try{localStorage.removeItem('be_trips_v1');localStorage.removeItem('be_lang_v2');}catch(e){}; true");

async function load(lang, extra = "") { await c.nav(url(`lang=${lang}${extra}`)); await c.waitReady(); await sleep(420); }
async function state() {
  return await c.ev(`(function(){
    var dg=document.querySelector('#list .day-group');
    var d=dg?dg.querySelector('details.day-multi'):null;
    if(!d) return {none:true};
    var sum=d.querySelector('summary'), grid=dg.querySelector(':scope > .grid');
    var q=function(sel){return d.querySelector(sel)};
    var gs=function(x){var s=getComputedStyle(x);return {bg:s.backgroundColor,img:s.backgroundImage,color:s.color,border:s.borderTopColor,font:s.fontSize}};
    var r=function(x){var b=x.getBoundingClientRect();return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height)}};
    var cto=q('.de-cta-open'), ctc=q('.de-cta-close');
    var ck=Array.from(d.querySelectorAll('.card')).filter(function(x){return x.checkVisibility?x.checkVisibility({checkVisibilityCSS:true}):x.getClientRects().length>0}).length;
    return {none:false, open:d.open, multiCards:d.querySelectorAll('.card').length, visibleMultiCards:ck, gridCards:grid?grid.children.length:0,
      total:document.querySelectorAll('#list .card').length, title:q('.de-title').innerText.trim(), kick:q('.de-kick').innerText.replace(/\\s+/g,' ').trim(),
      meta:q('.de-meta').innerText.trim(), count:q('.de-count').innerText.trim(), ctaOpenText:cto.innerText.trim(), ctaCloseText:ctc.innerText.trim(),
      ctaOpen:getComputedStyle(cto).display, ctaClose:getComputedStyle(ctc).display,
      sumText:sum.innerText.replace(/\\s+/g,' ').trim(), r:r(sum), rm:r(d), order: !!(d.compareDocumentPosition(grid) & Node.DOCUMENT_POSITION_FOLLOWING),
      css:gs(d), titleCss:gs(q('.de-title')), kickCss:gs(q('.de-kick')), countCss:gs(q('.de-count')),
      docW:document.documentElement.scrollWidth, iw:innerWidth, dark:matchMedia('(prefers-color-scheme: dark)').matches,
      overX:Array.from(document.querySelectorAll('#list *')).filter(function(x){var b=x.getBoundingClientRect();return b.width>0 && (b.right>innerWidth+1 || b.left<-1)}).slice(0,4).map(function(x){return x.className||x.tagName})
    };
  })()`);
}
async function clickSummary() { await c.ev("(function(){var d=document.querySelector('#list details.day-multi');if(d)d.querySelector('summary').click();return !!d;})()"); await sleep(380); }

// ---------- 1) default unfiltered, light 1280 ----------
await c.viewport(1280, 1000, false); await c.media("light"); await load("zh");
const zh = S("zh"), z = await state();
check("P42 今日默认：醒目多日横幅存在且默认收起（>4 条）", !z.none && z.open === false && z.multiCards > 4, JSON.stringify({ open: z.open, multiCards: z.multiCards, gridCards: z.gridCards, total: z.total }));
check("P42 横幅位于今日日期头之后、主 grid 之前", z.order === true && z.gridCards > 0, JSON.stringify({ order: z.order, gridCards: z.gridCards, r: z.r }));
check("P42 既有四件套复用：正在进行 / 多日活动 / P63 说明 / 数量 / 展开", z.kick.indexOf(zh.nowOngoing) >= 0 && z.title === zh.multiDayGroup && z.meta === P63_UI.zh.p63MultiNote && z.count === `${z.multiCards} 个活动` && z.ctaOpenText === zh.tripToolsExpand && z.ctaClose === "none", JSON.stringify({ kick: z.kick, title: z.title, meta: z.meta, count: z.count }));
check("P42 默认仍折叠且高度仅头部（≥74px、不含 61 张卡）", z.r.h >= 74 && z.r.h < 140, JSON.stringify(z.r));
check("P42 琥珀卡浅色样式生效（米金渐变/金边/18px 粗标题）", /linear-gradient/.test(z.css.img) && z.css.border !== "" && z.titleCss.font === "18px", JSON.stringify({ img: z.css.img, border: z.css.border, title: z.titleCss }));
check("P42 桌面无横向溢出", z.docW <= z.iw + 1, JSON.stringify({ docW: z.docW, iw: z.iw }));
await c.shot(OUT + "/p42_cdp_default_1280.png");

// click expand / collapse
await clickSummary();
let zo = await state();
check("P42 点横幅整行：展开全部多日卡 + CTA 变「收起」", zo.open === true && zo.visibleMultiCards === zo.multiCards && zo.multiCards > 4 && zo.ctaOpen === "none" && zo.ctaClose !== "none" && /收起|Einklappen|Collapse/.test(zo.sumText + zo.ctaCloseText), JSON.stringify({ open: zo.open, vis: zo.visibleMultiCards, n: zo.multiCards, cta: zo.ctaCloseText }));
await c.shot(OUT + "/p42_cdp_open_1280.png");
await clickSummary();
let zc = await state();
check("P42 再点收起：恢复折叠、高度回落", zc.open === false && zc.r.h < 140 && zc.ctaOpen !== "none", JSON.stringify({ open: zc.open, h: zc.r.h }));

// ---------- 2) filtered free + Minsk -> <=4 multi auto-open ----------
// P53（12-25）起 free=1 单独筛选有 6 条多日卡（>4，按规则保持折叠）；改用 free=1&city=Минск：
// 该组合当前 12 条（4 条多日 + 4 条今日单日 + 其它日期），仍覆盖“≤4 自动展开”。
await load("zh", `&city=${GOMEL}`);
const f = await state();
check("P42 筛选后（免费）≤4 条多日活动自动展开", f.open === true && f.multiCards > 0 && f.multiCards <= 4 && f.visibleMultiCards === f.multiCards && f.ctaClose !== "none" && f.gridCards >= 1, JSON.stringify({ open: f.open, multi: f.multiCards, grid: f.gridCards, total: f.total }));
check("P42 筛选场景：横幅在今日 live 卡之后 / 网格前，数量文案正确", f.count === `${f.multiCards} 个活动` && f.order === true && f.title === zh.multiDayGroup, JSON.stringify({ count: f.count, order: f.order }));
await c.shot(OUT + "/p42_cdp_filter_1280.png");
await c.ev("window.scrollTo(0, Math.max(0, document.querySelector('#list details.day-multi').getBoundingClientRect().top + scrollY - 78)); true"); await sleep(250);
await c.shot(OUT + "/p42_cdp_filter_1280_banner.png");
await c.ev("window.scrollTo(0, 0); true"); await sleep(100);

// ---------- 3) 390 mobile: filtered open, toggling, overflow ----------
await c.viewport(390, 844, true); await c.media("light"); await load("zh", `&city=${GOMEL}`);
const m = await state();
check("P42 390 筛选：默认展开、两列/单列自适应不横溢", m.open === true && m.visibleMultiCards === m.multiCards && m.docW <= m.iw + 1 && m.overX.length === 0, JSON.stringify({ open: m.open, docW: m.docW, iw: m.iw, overX: m.overX }));
check("P42 390：标题/CTA/数量都在横幅内且可点（头部高≥64）", m.r.h >= 64 && m.r.w > 300 && m.title === zh.multiDayGroup && m.ctaClose !== "none", JSON.stringify({ r: m.r, title: m.title }));
await c.shot(OUT + "/p42_cdp_filter_390.png");
await c.ev("window.scrollTo(0, Math.max(0, document.querySelector('#list details.day-multi').getBoundingClientRect().top + scrollY - 82)); true"); await sleep(250);
await c.shot(OUT + "/p42_cdp_filter_390_banner.png");
await c.ev("window.scrollTo(0, 0); true"); await sleep(100);
await clickSummary();
const mc = await state();
check("P42 390：点横幅能收起（CTA 展开、卡隐藏），再点再展开", mc.open === false && mc.visibleMultiCards === 0 && mc.ctaOpen !== "none", JSON.stringify({ open: mc.open, vis: mc.visibleMultiCards }));
await clickSummary();
const mo = await state();
check("P42 390：再次点击恢复展开", mo.open === true && mo.visibleMultiCards === mo.multiCards, JSON.stringify({ open: mo.open, vis: mo.visibleMultiCards }));

// ---------- 4) 390 dark ----------
await c.media("dark"); await load("zh", `&city=${GOMEL}`);
const md = await state();
const darkOk = /42, 33, 25/.test(md.css.img) && /255, 240, 216/.test(md.titleCss.color) && /245, 185, 104/.test(md.kickCss.color) && /240, 189, 121/.test(md.countCss.bg);
check("P42 390 深色：琥珀横幅有专属暗色（暗棕底/亮标题/金 kicker/金数量）", md.dark && darkOk && md.open === true && md.docW <= md.iw + 1, JSON.stringify({ bg: md.css.img, title: md.titleCss.color, kick: md.kickCss.color, count: md.countCss.bg, docW: md.docW }));
await c.shot(OUT + "/p42_cdp_dark_filter_390.png");

// ---------- 5) default dark 390 (still collapsed) ----------
await load("zh");
const mdd = await state();
check("P42 390 深色默认：>4 条仍折叠、仍醒目且无横溢", mdd.open === false && mdd.multiCards > 4 && mdd.r.h >= 64 && mdd.r.h < 140 && /42, 33, 25/.test(mdd.css.img) && mdd.docW <= mdd.iw + 1, JSON.stringify({ open: mdd.open, n: mdd.multiCards, r: mdd.r }));
await c.shot(OUT + "/p42_cdp_dark_default_390.png");

// ---------- 6) desktop dark default ----------
await c.viewport(1280, 1000, false); await c.media("dark"); await load("zh");
const dd = await state();
check("P42 1280 深色默认：与浅色同样折叠/顺序/无横溢", dd.open === false && dd.order === true && dd.multiCards > 4 && dd.docW <= dd.iw + 1, JSON.stringify({ open: dd.open, n: dd.multiCards, docW: dd.docW }));
await c.shot(OUT + "/p42_cdp_dark_default_1280.png");

// ---------- 7) German + Russian filtered ----------
await c.media("light"); await load("de", `&city=${GOMEL}`);
const de = await state(); const ds = S("de");
check("P42 德语筛选：标题/数量/CTA 全本地化且自动展开、不破坏布局", de.open === true && de.title === ds.multiDayGroup && de.count === `4 Veranstaltungen` && de.ctaCloseText === ds.tripToolsCollapse && de.docW <= de.iw + 1, JSON.stringify({ title: de.title, count: de.count, cta: de.ctaCloseText, docW: de.docW }));
await c.shot(OUT + "/p42_cdp_de_1280.png");
await load("ru", `&city=${GOMEL}`);
const ru = await state(); const rs = S("ru");
check("P42 俄语筛选：Ру 文案/自动展开正常", ru.open === true && ru.title === rs.multiDayGroup && ru.kick.toLowerCase().indexOf(rs.nowOngoing.toLowerCase()) >= 0 && ru.ctaCloseText === rs.tripToolsCollapse && ru.multiCards > 0 && ru.multiCards <= 4, JSON.stringify({ title: ru.title, kick: ru.kick, count: ru.count }));
await c.shot(OUT + "/p42_cdp_ru_1280.png");

check("P42 全程无 JS 运行时异常", c.errs.length === errs0, JSON.stringify(c.errs.slice(errs0)));

try { await c.send("Page.removeScriptToEvaluateOnNewDocument", { identifier: p42Inj.result.identifier }); } catch (e) {}
console.log(`\n==== ${pass}/${pass + fail} 通过 ====`);
if (fail) console.log("失败项:", fails.join("; "));
try { c.ws.close(); } catch (e) { }
process.exit(fail ? 1 : 0);
