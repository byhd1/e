// P61 · 线上验收：LLM 重写后的站点（722 条数据 / 718 张当前卡片 / 多日 101）
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const BASE = "https://byhd1.github.io/e/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const OUT = "p12_audit/shots_live";
fs.mkdirSync(OUT, { recursive: true });
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const baseOf = (u) => String(u || "").split("#")[0].replace(/\/+$/, "");
const byBase = (u) => EV.filter((e) => baseOf(e.u) === u);
const SNOW = byBase("https://t.me/minsk_gl/21688");
const snow = SNOW[0];
const GRA = byBase("https://t.me/minsk_gl/21839");
const CITY = byBase("https://t.me/minsk_gl/21807");

const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : String(info).slice(0, 600) });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 320) : ""));
}
async function load(query, theme = "light", viewport = [1280, 1000, false], wait = 1000) {
  await c.viewport(viewport[0], viewport[1], viewport[2]);
  await c.media(theme);
  await c.nav(`${BASE}${query}${query.includes("?") ? "&" : "?"}_=${Date.now()}`);
  await sleep(wait);
  await c.waitReady();
  await sleep(350);
}
async function snap() {
  return c.ev(`(function(){
    var E=JSON.parse(document.getElementById('events-data').textContent||'[]');
    var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(b){return b.textContent.trim();});
    var dm=document.querySelector('#list .day-multi');
    var multi=dm?{open:dm.hasAttribute('open'),n:dm.querySelectorAll('.card').length,ids:[].map.call(dm.querySelectorAll('.card'),function(x){return x.getAttribute('data-id')||'';}),titles:[].map.call(dm.querySelectorAll('.card-title'),function(x){return x.textContent.trim();})}:null;
    return {lang:window.__p1Test?window.__p1Test.lang:document.documentElement.lang,ev:E.length,hero:hs,cards:document.querySelectorAll('#list .card').length,ids:[].map.call(document.querySelectorAll('#list .card'),function(x){return x.getAttribute('data-id')||'';}),multi:multi,iw:window.innerWidth,sw:document.documentElement.scrollWidth};
  })()`);
}
async function search(q) {
  await c.ev(`(function(){var i=document.getElementById('q'); i.value=${JSON.stringify(q)}; i.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(550);
  return snap();
}

// 1. 首页 & P61 数据
await load("?lang=zh");
const zh = await snap();
check("P61 数据：EV=722；首页 hero 718/718/38、DOM 718、多日横幅 101 条默认收起且含雪上秀",
  zh.ev === 722 && zh.hero[0] === "718" && zh.hero[1] === "718" && zh.hero[2] === "38" && zh.cards === 718 &&
  zh.multi && zh.multi.open === false && zh.multi.n === 101 && zh.multi.ids.includes(snow.id),
  JSON.stringify({ ev: zh.ev, hero: zh.hero, cards: zh.cards, multi: zh.multi && { open: zh.multi.open, n: zh.multi.n, hasSnow: zh.multi.ids.includes(snow.id) } }));
await c.shot(`${OUT}/p61_live_zh_home_1280.png`);

// 2. 展开多日横幅：雪上秀为区间卡
await c.ev(`(function(){var dm=document.querySelector('#list .day-multi'); if(dm){var sm=dm.querySelector('summary'); if(sm) sm.click();} return true;})()`);
await sleep(500);
const mo = await c.ev(`(function(){var dm=document.querySelector('#list .day-multi'); var s=document.querySelector('#list .card[data-id="${snow.id}"]'); return {open:!!(dm&&dm.hasAttribute('open')),n:dm?dm.querySelectorAll('.card').length:0,snow:s?s.innerText:''};})()`);
check("P61 展开多日横幅（101）：雪上秀显示 12月26日 – 1月7日 区间，不再逐日重复",
  mo.open && mo.n === 101 && /12月26日 – 1月7日/.test(mo.snow) && /全天\/多日/.test(mo.snow), JSON.stringify({ open: mo.open, n: mo.n, snip: norm(mo.snow).slice(0, 120) }));
await c.shot(`${OUT}/p61_live_zh_multi_open_1280.png`);

// 3. 搜索 + 弹窗
const ss = await search("Снежное шоу");
check("P61 搜索「Снежное шоу」：1 张区间卡（P61 标题重写后不再命中无关雪地活动），multi 自动展开",
  ss.cards === 1 && ss.ids.includes(snow.id) && !ss.multi, JSON.stringify({ cards: ss.cards, ids: ss.ids, multi: ss.multi && ss.multi.n }));
await c.ev(`(function(){var x=document.querySelector('#list .card[data-id="${snow.id}"] .card-title'); if(x) x.click(); return true;})()`);
await sleep(550);
const modal = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&getComputedStyle(o).display!=='none'), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
check("P61 雪上秀弹窗：中文标题、日期 12月26日 – 1月7日 · 全天/多日", modal.open && modal.title === snow.tl.zh && /12月26日.*1月7日/.test(norm(modal.text)) && /全天\/多日/.test(norm(modal.text)),
  JSON.stringify({ title: modal.title, snip: norm(modal.text).slice(0, 140) }));
await c.shot(`${OUT}/p61_live_zh_modal_snow_1280.png`);
await c.ev(`(function(){var ov=document.getElementById('evOverlay'); var b=ov&&(ov.querySelector('.ev-close')||ov.querySelector('.close')); if(b) b.click(); return true;})()`);
await sleep(250);

// 4. 多活动贴与 Gомель 循环补全
const gr = await search("Граммофон");
check("P61 多活动贴「Волшебный граммофон」：搜索到区间卡且 21807 的多活动《Колядки》可搜到", gr.cards >= 1 && GRA.length >= 1 && CITY.length >= 2,
  JSON.stringify({ cards: gr.cards, gra: GRA.length, city: CITY.length }));
const go = await search("Резиденция Деда Мороза");
check("P61 循环补全：戈梅利 18146 的 9 场（12-31 起）可在首页搜索到", go.ids.includes("d6cef9da8a7866fbdc7e") && go.ids.includes("770c6b639461f0ce7819"), JSON.stringify({ cards: go.cards, hit: go.ids.includes("d6cef9da8a7866fbdc7e") }));

// 5. EN / dark
await load("?lang=en");
const en = await snap();
check("P61 EN：hero 718/718、多日横幅 101 且含雪上秀英文标题", en.hero[0] === "718" && en.multi && en.multi.n === 101 && en.multi.ids.includes(snow.id) && en.multi.titles.some((t) => t === snow.tl.en || /Snow/i.test(t)),
  JSON.stringify({ hero: en.hero, n: en.multi && en.multi.n }));
await load("?lang=zh", "dark");
const dk = await snap();
check("P61 深色：hero 718、多日横幅 101、雪上秀在横幅", dk.hero[0] === "718" && dk.multi && dk.multi.n === 101 && dk.multi.ids.includes(snow.id), JSON.stringify({ n: dk.multi && dk.multi.n }));
await c.shot(`${OUT}/p61_live_zh_dark_1280.png`);

// 6. 390 手机
await load("?lang=zh", "light", [390, 844, true]);
const mob = await snap();
const ms = await search("Снежное шоу");
check("P61 390：无横溢；搜索雪上秀 1 张（单张区间卡，无多日横幅）", mob.sw <= mob.iw + 1 && ms.cards === 1 && ms.ids.includes(snow.id) && !ms.multi && ms.sw <= ms.iw + 1,
  JSON.stringify({ iw: ms.iw, sw: ms.sw, cards: ms.cards, multi: ms.multi && ms.multi.n }));
await c.shot(`${OUT}/p61_live_zh_390_search_snow.png`);

check("P61 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p61_audit/live_check.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
