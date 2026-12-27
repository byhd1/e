// P60 · 线上验证：长周期循环活动显示为“持续多日的活动”区间卡（live 698/696，多日 87）
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const BASE = "https://byhd1.github.io/e/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const OUT = "p12_audit/shots_live";
fs.mkdirSync(OUT, { recursive: true });
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const baseOf = (u) => String(u || "").split("#")[0].replace(/\/+$/, "");
const byBase = (u) => EV.filter((e) => baseOf(e.u) === u);
const SNOW = "https://t.me/minsk_gl/21688";
const DINAMO = "https://t.me/minsk_gl/21411";
const LIGHT = "https://t.me/brest_gl/18012";
const MANIFEST = "https://t.me/minsk_gl/21839";
const CITY = "https://t.me/minsk_gl/21807";
const snow = EV.find((e) => e.id === "72d20497f02a692e6253");
const dinamo = EV.find((e) => e.id === "d22d3ba1e4e2ef270a9b");
const svet = EV.find((e) => e.id === "f75a33708495edf62c55");
const cityB = EV.find((e) => baseOf(e.u) === CITY && !e.sd);

const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : String(info).slice(0, 600) });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 320) : ""));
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
    var snowCard=document.querySelector('#list .card[data-id="72d20497f02a692e6253"]');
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
check("P60 数据：EV 698；雪上秀/迪纳摩/灯乐/集市等为区间卡（各 1 条）",
  EV.length === 698 && snow && snow.d === "2027-01-07" && snow.sd === "2026-12-26" && snow.e === "2027-01-07" && snow.tm === "19:00"
  && dinamo.sd === "2026-12-22" && dinamo.d === "2027-01-07" && svet.sd === "2026-12-18" && svet.d === "2027-01-20"
  && counts[SNOW].length === 1 && counts[DINAMO].length === 1 && counts[LIGHT].length === 1 && counts[MANIFEST].length === 1 && counts[CITY].length === 2,
  JSON.stringify({ n: EV.length, snow: [snow.sd, snow.d, snow.tm], dinamo: [dinamo.sd, dinamo.d, dinamo.tm], city: counts[CITY].length }));

// 2. 首页 1280 zh
await load("?lang=zh");
const home = await snap();
check("P60 首页：hero 696/696/38、DOM 696；多日横幅 87 条默认收起，含雪上秀且不在普通日网格",
  home.ev === 698 && home.cards === 696 && home.hero[0] === "696" && home.hero[1] === "696" && home.hero[2] === "38"
  && home.multi && home.multi.open === false && home.multi.n === 87 && home.multi.ids.includes(snow.id)
  && home.snowCard && home.snowCard.inMulti === true && home.snowCard.title === snow.tl.zh && /全天\/多日/.test(norm(home.snowCard.text)),
  JSON.stringify({ hero: home.hero, cards: home.cards, multi: home.multi && { open: home.multi.open, n: home.multi.n }, snow: home.snowCard && { inMulti: home.snowCard.inMulti, title: home.snowCard.title } }));
await c.shot(`${OUT}/p60_live_zh_home_1280.png`);

// 3. 展开多日横幅
await c.ev(`(function(){var dm=document.querySelector('#list .day-multi'); if(dm){dm.querySelector('summary').click();} return true;})()`);
await sleep(500);
const opened = await snap();
check("P60 展开多日横幅：87 条可见，雪上秀仍为区间卡（12月26日 – 1月7日）",
  opened.multi && opened.multi.open === true && opened.multi.n === 87 && opened.snowCard && opened.snowCard.inMulti === true && /12月26日.*1月7日/.test(norm(opened.snowCard.text)),
  JSON.stringify({ open: opened.multi && opened.multi.open, n: opened.multi && opened.multi.n, snow: norm(opened.snowCard && opened.snowCard.text).slice(0, 180) }));
await c.shot(`${OUT}/p60_live_zh_multi_open_1280.png`);

// 4. 搜索雪上秀
const ss = await search("Снежное шоу");
check("P60 搜索「Снежное шоу」：2 张，multi 自动展开 1 条（雪上秀区间）",
  ss.cards === 2 && ss.multi && ss.multi.open === true && ss.multi.n === 1 && ss.multi.ids.includes(snow.id),
  JSON.stringify({ cards: ss.cards, multi: ss.multi && { open: ss.multi.open, n: ss.multi.n, ids: ss.multi.ids } }));
await c.shot(`${OUT}/p60_live_zh_search_snow_1280.png`);

// 5. 雪上秀弹窗
await c.ev(`(function(){var x=document.querySelector('#list .card[data-id="${snow.id}"] .card-title')||document.querySelector('#list .card[data-id="${snow.id}"]'); if(x) x.click(); return true;})()`);
await sleep(500);
const modal = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&getComputedStyle(o).display!=='none'), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
check("P60 雪上秀弹窗：标题=中文 tl.zh，日期为 12月26日 – 1月7日 · 全天/多日",
  modal.open && modal.title === snow.tl.zh && /12月26日.*1月7日/.test(norm(modal.text)) && /全天\/多日/.test(norm(modal.text)),
  JSON.stringify({ open: modal.open, title: modal.title, snip: norm(modal.text).slice(0, 180) }));
await c.shot(`${OUT}/p60_live_zh_modal_snow_1280.png`);
await c.ev(`(function(){var ov=document.getElementById('evOverlay'); if(ov){var b=ov.querySelector('.ev-close')||ov.querySelector('.close'); if(b) b.click();} return true;})()`);
await sleep(300);

// 6. 其他关键词
const sd = await search("Динамо");
check("P60 搜索「Динамо」：5 张，含迪纳摩冰场区间卡", sd.cards === 5 && sd.ids.includes(dinamo.id),
  JSON.stringify({ cards: sd.cards }));
const sv = await search("Светомузыкальная");
check("P60 搜索「Светомузыкальная」：1 张区间卡 f75a", sv.cards === 1 && sv.ids.includes(svet.id), JSON.stringify({ cards: sv.cards }));
const pr = await search("Верхнем городе");
check("P60 搜索「Верхнем городе」：2 张（区间 c2ac + 01-07 b365）", pr.cards === 2 && pr.ids.includes("c2ac683728740b1005f1") && cityB && pr.ids.includes(cityB.id),
  JSON.stringify({ cards: pr.cards }));

// 7. 日期范围
await load("?lang=zh&date=range&from=2026-12-28&to=2026-12-29");
const rg = await snap();
check("P60 日期范围 12-28..12-29：雪上秀区间仍可见", rg.ids.includes(snow.id) || (rg.multi && rg.multi.ids.includes(snow.id)),
  JSON.stringify({ cards: rg.cards, multi: !!(rg.multi && rg.multi.ids.includes(snow.id)) }));
await c.shot(`${OUT}/p60_live_zh_range_2829_1280.png`);

// 8. EN & dark
await load("?lang=en");
const en = await snap();
check("P60 EN：hero 696/696、多日横幅含雪上秀（英文标题）", en.hero[0] === "696" && en.multi && en.multi.ids.includes(snow.id) && en.multi.titles.some((t) => t === snow.tl.en || /Snow/i.test(t)),
  JSON.stringify({ hero: en.hero, hit: en.multi && en.multi.ids.includes(snow.id) }));
await load("?lang=zh", "dark");
const dk = await snap();
const dkBg = await c.ev(`getComputedStyle(document.body).backgroundColor`);
check("P60 深色：布局一致、多日横幅 87、雪上秀在横幅", dk.hero[0] === "696" && dk.multi && dk.multi.n === 87 && dk.multi.ids.includes(snow.id) && dkBg === "rgb(15, 20, 28)",
  JSON.stringify({ bg: dkBg, n: dk.multi && dk.multi.n }));
await c.shot(`${OUT}/p60_live_zh_dark_1280.png`);

// 9. 390 手机
await load("?lang=zh", "light", [390, 844, true]);
const mob = await snap();
const mss = await search("Снежное шоу");
check("P60 390：无横溢；搜索雪上秀 2 张、multi 1 条，区间卡含全天/多日", mob.sw <= mob.iw + 1 && mss.cards === 2 && mss.multi && mss.multi.n === 1 && mss.multi.ids.includes(snow.id) && mss.sw <= mss.iw + 1,
  JSON.stringify({ iw: mss.iw, sw: mss.sw, cards: mss.cards, multi: mss.multi && mss.multi.n }));
await c.shot(`${OUT}/p60_live_zh_390_search_snow.png`);

check("P60 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p60_audit/live_check.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
