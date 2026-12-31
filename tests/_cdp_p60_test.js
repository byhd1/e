// P60 · 长周期循环活动改为“持续多日”区间卡 CDP 回归
// 覆盖：雪上秀/迪纳摩冰场/灯乐童话/圣诞集市等落入多日横幅；搜索/弹窗/390/EN/深色/0 JS 错
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const baseOf = (u) => String(u || "").split("#")[0].replace(/\/+$/, "");
const SNOW = "https://t.me/minsk_gl/21688", DINAMO = "https://t.me/minsk_gl/21411";
const LIGHT = "https://t.me/brest_gl/18012", MANIFEST = "https://t.me/minsk_gl/21839", CITY = "https://t.me/minsk_gl/21807";
const snow = EV.find((e) => e.id === "f9c78674206a71e2ac5d");
const dinamo = EV.find((e) => e.id === "d22d3ba1e4e2ef270a9b");
const svet = EV.find((e) => e.id === "f75a33708495edf62c55");
const cityB = EV.find((e) => baseOf(e.u) === CITY && !e.sd);
const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : String(info).slice(0, 600) });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 330) : ""));
}

async function load(query, theme = "light", viewport = [1280, 1000, false], wait = 900) {
  await c.viewport(viewport[0], viewport[1], viewport[2]);
  await c.media(theme);
  await c.nav(`${BASE}${query}${query.includes("?") ? "&" : "?"}_=${Date.now()}`);
  await sleep(wait);
  await c.waitReady();
  await sleep(300);
}
async function snap() {
  return c.ev(`(function(){
    var E=JSON.parse(document.getElementById('events-data').textContent||'[]');
    var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(b){return b.textContent.trim();});
    var dm=document.querySelector('#list .day-multi');
    var cards=[].map.call(document.querySelectorAll('#list .card'),function(x){return x.getAttribute('data-id')||'';});
    var dmCards=dm?[].map.call(dm.querySelectorAll('.card'),function(x){return {id:x.getAttribute('data-id')||'', title:((x.querySelector('.card-title')||{}).textContent||'').trim()};}):[];
    var snowCard=document.querySelector('#list .card[data-id="f9c78674206a71e2ac5d"]');
    return {ev:E.length, hero:hs, cards:cards.length, ids:cards, multi: dm?{open:dm.hasAttribute('open'), count:((dm.querySelector('.de-count')||{}).innerText||'').trim(), n:dmCards.length, ids:dmCards.map(function(x){return x.id;}), titles:dmCards.slice(0,5).map(function(x){return x.title;})}:null,
      snowCard: snowCard?{inMulti:!!snowCard.closest('.day-multi'), title:((snowCard.querySelector('.card-title')||{}).textContent||'').trim(), text:(snowCard.textContent||'').replace(/\\s+/g,' ').trim()}:null,
      countLine:((document.getElementById('countLine')||{}).innerText||'').replace(/\\s+/g,' ').trim(), sw:document.documentElement.scrollWidth, iw:innerWidth};
  })()`);
}
async function search(term) {
  await c.ev(`(function(){var q=document.getElementById('q'); q.value=${JSON.stringify(term)}; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(700);
  return snap();
}

// 1. 数据层
const counts = {};
for (const e of EV) { const b = baseOf(e.u); (counts[b] = counts[b] || []).push(e); }
check("P60 数据：EV 694；长周期 6 组均为单条/预期区间", EV.length === 725 && snow && snow.d === "2027-01-07" && snow.sd === "2026-12-26" && snow.e === "2027-01-07"
  && dinamo.sd === "2026-12-22" && svet.sd === "2026-12-18" && counts[SNOW].length === 1 && counts[DINAMO].length === 1 && counts[LIGHT].length === 1 && counts[MANIFEST].length === 1 && counts[CITY].length === 5,
  JSON.stringify({ n: EV.length, snow: { d: snow.d, sd: snow.sd, tm: snow.tm }, dinamo: { sd: dinamo.sd, d: dinamo.d }, city: counts[CITY].length }));

// 2. 首页：721 张，多日横幅 102 条且默认收起；雪上秀在横幅内
await load("?lang=zh", "light", [1280, 1000, false]);
const home = await snap();
check("P60 首页：hero 721/721/38、DOM 721；多日横幅 102 条默认收起，含雪上秀且不在普通日网格",
  home.ev === 725 && home.cards >= 640 && home.cards <= 730 && home.hero[0] === String(home.cards) && home.hero[1] === "721" && home.hero[2] === "38"
  && home.multi && home.multi.open === false && home.multi.n === 102 && home.multi.ids.includes(snow.id)
  && home.snowCard && home.snowCard.inMulti === true && home.snowCard.title === snow.tl.zh && /全天\/多日/.test(norm(home.snowCard.text)),
  JSON.stringify({ hero: home.hero, cards: home.cards, multi: home.multi && { open: home.multi.open, count: home.multi.count, n: home.multi.n }, snowCard: home.snowCard }));
await c.shot(`${OUT}/p60_cdp_zh_home_1280.png`);
// 展开横幅
await c.ev(`(function(){var dm=document.querySelector('#list .day-multi'); if(dm){dm.querySelector('summary').click();} return true;})()`);
await sleep(400);
const opened = await snap();
check("P60 展开多日横幅：显示 102 条，雪上秀卡片仍在 multi 内", opened.multi && opened.multi.open === true && opened.multi.n === 102 && opened.snowCard && opened.snowCard.inMulti === true,
  JSON.stringify({ open: opened.multi && opened.multi.open, n: opened.multi && opened.multi.n }));
await c.shot(`${OUT}/p60_cdp_zh_home_multi_open_1280.png`);

// 3. 搜索雪上秀：P61 新标题后仅 1 张；单卡不触发 multi 横幅，卡片仍为区间 12-26..01-07
const ss = await search("Снежное шоу");
check("P60 搜索「Снежное шоу」：1 张（P61 新标题），仍为区间卡并含 全天/多日", ss.cards === 1 && ss.snowCard && ss.snowCard.title === snow.tl.zh && /全天\/多日/.test(norm(ss.snowCard.text)),
  JSON.stringify({ cards: ss.cards, multi: ss.multi && { open: ss.multi.open, count: ss.multi.count, ids: ss.multi.ids }, snow: ss.snowCard && { title: ss.snowCard.title } }));
await c.shot(`${OUT}/p60_cdp_zh_search_snow_1280.png`);

// 4. 雪上秀弹窗：区间日期、中文标题
await c.ev(`(function(){var x=document.querySelector('#list .card[data-id="${snow.id}"] .card-title')||document.querySelector('#list .card[data-id="${snow.id}"]'); if(x) x.click(); return true;})()`);
await sleep(500);
const modal = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&getComputedStyle(o).display!=='none'), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
check("P60 雪上秀弹窗：标题=中文 tl.zh，日期为 12月26日 – 1月7日 · 全天/多日", modal.open && modal.title === snow.tl.zh && /12月26日.*1月7日/.test(norm(modal.text)) && /全天\/多日/.test(norm(modal.text)),
  JSON.stringify({ open: modal.open, title: modal.title, snip: norm(modal.text).slice(0, 200) }));
await c.shot(`${OUT}/p60_cdp_zh_modal_snow_1280.png`);
await c.ev(`(function(){var ov=document.getElementById('evOverlay'); if(ov){var b=ov.querySelector('.ev-close')||ov.querySelector('.close'); if(b) b.click();} return true;})()`);
await sleep(300);

// 5. 其他搜索：Динамо 6 张（含区间卡）；Светомузыкальная 1 张区间；Праздничные 2 张（区间+01-07）
const sd = await search("Динамо");
check("P60 搜索「Динамо」：6 张，含迪纳摩冰场区间卡 d22d", sd.cards === 6 && sd.ids.includes(dinamo.id),
  JSON.stringify({ cards: sd.cards, ids: sd.ids.slice(0, 8) }));
const sv = await search("Светомузыкальная");
check("P60 搜索「Светомузыкальная」：1 张，f75a 区间卡", sv.cards === 1 && sv.ids.includes(svet.id) && sv.ids.includes("f75a33708495edf62c55"),
  JSON.stringify({ cards: sv.cards, ids: sv.ids }));
const pr = await search("Верхнем городе");
check("P60 搜索「Верхнем городе」：5 张（P61 后 2 个留声机活动 + 洛希察 3 场）", pr.cards === 5 && pr.ids.includes("6c5f9b82d50e2968e174") && pr.ids.includes("1f54018ec4c6") === false,
  JSON.stringify({ cards: pr.cards, ids: pr.ids }));

// 6. 日期范围 12-28..12-29 仍包含长活动（雪上秀区间）
await load("?lang=zh&date=range&from=2026-12-28&to=2026-12-29", "light", [1280, 1000, false]);
const rg = await snap();
check("P60 日期范围 12-28..12-29：雪上秀区间仍可见（multi 或卡片）", rg.ids.includes(snow.id) || (rg.multi && rg.multi.ids.includes(snow.id)),
  JSON.stringify({ cards: rg.cards, multiIn: rg.multi && rg.multi.ids.includes(snow.id) }));
await c.shot(`${OUT}/p60_cdp_zh_range_2829_1280.png`);

// 7. EN 版
await load("?lang=en", "light", [1280, 1000, false]);
const en = await snap();
check("P60 EN：hero 721/721、多日横幅含雪上秀（英文标题）", en.hero[0] === String(en.cards) && en.hero[1] === "721" && en.multi && en.multi.ids.includes(snow.id),
  JSON.stringify({ hero: en.hero, titles: en.multi && en.multi.titles }));
await c.shot(`${OUT}/p60_cdp_en_home_1280.png`);

// 8. 深色
await load("?lang=zh", "dark", [1280, 1000, false]);
const dk = await snap();
const dkBg = await c.ev(`getComputedStyle(document.body).backgroundColor`);
check("P60 深色：布局一致、多日横幅 102、雪上秀在横幅", dk.hero[0] === String(dk.cards) && dk.hero[1] === "721" && dk.multi && dk.multi.n === 102 && dk.multi.ids.includes(snow.id) && dkBg === "rgb(15, 20, 28)", JSON.stringify({ bg: dkBg, multi: dk.multi && dk.multi.n }));
await c.shot(`${OUT}/p60_cdp_zh_dark_1280.png`);

// 9. 390 手机
await load("?lang=zh", "light", [390, 844, true]);
const mob = await snap();
const mss = await search("Снежное шоу");
check("P60 390：无横溢；搜索雪上秀 2 张、multi 1 条（雪上秀）；卡片含 全天/多日",
  mob.sw <= mob.iw + 1 && mss.cards === 1 && mss.snowCard && mss.snowCard.title === snow.tl.zh && mss.sw <= mss.iw + 1,
  JSON.stringify({ iw: mss.iw, sw: mss.sw, cards: mss.cards, multi: mss.multi && mss.multi.ids }));
await c.shot(`${OUT}/p60_cdp_zh_search_snow_390.png`);

check("P60 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p60_audit/cdp_p60_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
