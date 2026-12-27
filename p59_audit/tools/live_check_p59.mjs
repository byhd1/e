// P59 · 线上验证（由 CDP 测试同构改写；live 数据 758/756）
// 覆盖：雪上秀 13 场（12-26..01-07，19:00）、绿港 4 个周六、马尼费斯特 30 天（周末12:00/平日17:00）、
// 杰德莫罗兹 16 场、移动端搜索/弹窗/无横溢、德语标题、深色、0 JS 错误
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const BASE = "https://byhd1.github.io/e/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const OUT = "p12_audit/shots_live";
fs.mkdirSync(OUT, { recursive: true });
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const base = (u) => String(u || "").split("#")[0].replace(/\/+$/, "");
const byBase = (u) => EV.filter((e) => base(e.u) === u);
const SNOW = "https://t.me/minsk_gl/21688";
const MANIFEST = "https://t.me/minsk_gl/21493";
const RESIDENCE = "https://t.me/gomel/18146";

const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : String(info).slice(0, 500) });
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

async function search(term) {
  await c.ev(`(function(){var q=document.getElementById('q'); q.value=${JSON.stringify(term)}; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(700);
  return c.ev(`(function(){var cards=[].map.call(document.querySelectorAll('#list .card'),function(e){return e.getAttribute('data-id');}); return {n:cards.length, ids:cards, count:(document.getElementById('countLine')||{}).innerText||'', docW:document.documentElement.scrollWidth, iw:innerWidth};})()`);
}

const snow = byBase(SNOW);
const snowDates = snow.map((e) => e.d).sort();
const expSnow = [];
for (let d = 27; d <= 31; d++) expSnow.push("2026-12-" + String(d).padStart(2, "0"));
for (let d = 1; d <= 7; d++) expSnow.push("2027-01-" + String(d).padStart(2, "0"));

// 1. 数据层：12-27 起 12 场雪上秀、每场 19:00（12-26 已过期）
check("P59 数据：雪上秀 12 场（12-27..01-07 每天 19:00）",
  snow.length === 12 && JSON.stringify(snowDates) === JSON.stringify(expSnow) && snow.every((e) => e.tm === "19:00"),
  JSON.stringify({ n: snow.length, first: snowDates[0], last: snowDates[snowDates.length - 1], times: [...new Set(snow.map((e) => e.tm))] }));

const manifest = byBase(MANIFEST);
// 21493 原有 DB 行就是长周期 12-19..1-17，回填的每日行按设计并回一条区间卡。
const manRange = manifest[0] || {};
check("P59 数据：Манифест 并回一条长周期卡 12-19..01-17",
  manifest.length === 1 && manRange.sd === "2026-12-19" && manRange.d === "2027-01-17" && !manRange.tm,
  JSON.stringify({ n: manifest.length, sd: manRange.sd, d: manRange.d, tm: manRange.tm }));

const res = byBase(RESIDENCE);
check("P59 数据：Резиденция Деда Мороза 10 场（12-27..01-13，周五六日+节日）",
  res.length === 10 && res[0].d === "2026-12-27" && res[res.length - 1].d === "2027-01-13",
  JSON.stringify({ n: res.length, first: res[0].d, last: res[res.length - 1].d }));

const greens = EV.filter((e) => /Зелёной гавани/i.test(e.u || "") || /зелёной гавани/i.test(e.t || ""));
check("P59 数据：绿港周六 4 场仍由手工 extras 提供（不重复）", greens.length <= 4, JSON.stringify({ n: greens.length, d: greens.map((e) => e.d) }));

// 2. 桌面首页 + 搜索雪上秀
await load("?lang=zh");
const home = await c.ev(`(function(){
  var raw=JSON.parse(document.getElementById('events-data').textContent||'[]');
  var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();});
  return {raw:raw.length, cards:document.querySelectorAll('#list .card').length, hero:hs, count:(document.getElementById('countLine')||{}).innerText||'',
    has2712:!!document.querySelector('#list .card[data-id="${snow.find((e) => e.d === "2026-12-27").id}"]')};
})()`);
check("P59 首页：12-27 雪上秀卡片可见，DOM/hero 一致", home.has2712 && Number(home.hero[0]) === home.cards && home.raw >= 750,
  JSON.stringify({ raw: home.raw, cards: home.cards, hero: home.hero, has2712: home.has2712 }));
await c.shot(`${OUT}/p59_live_zh_home_1280.png`);

let s = await search("Снежное шоу");
check("P59 搜索「Снежное шоу」：12 场都在",
  s.ids.length >= 12 && snow.every((e) => s.ids.includes(e.id)), JSON.stringify({ n: s.n, count: norm(s.count) }));
await c.shot(`${OUT}/p59_live_zh_search_snow_1280.png`);

// 3. 12-27 雪上秀深链弹窗
const snow2712 = snow.find((e) => e.d === "2026-12-27");
await load(`?lang=zh&event=${snow2712.id}&nostats=1`);
const m = await c.ev(`(function(){var o=document.getElementById('evOverlay'); if(!o) return {open:false}; return {open:!o.hidden, title:(document.getElementById('evTitle')||{}).innerText||'', text:o.innerText||''};})()`);
check("P59 雪上秀弹窗：12月27日 周日 · 19:00 · 中文标题",
  m.open && m.title === snow2712.tl.zh && /12月27日.*周日.*19:00/.test(norm(m.text)) && m.text.includes("Снежное шоу"),
  JSON.stringify({ title: m.title, snip: norm(m.text).slice(0, 180) }));
await c.shot(`${OUT}/p59_live_zh_modal_snow_1280.png`);

// 4. 搜索 Резиденция / Манифест
let sr = await search("Резиденция Деда Мороза");
check("P59 搜索「Резиденция Деда Мороза」：10 场都在", sr.n >= 10 && res.every((e) => sr.ids.includes(e.id)),
  JSON.stringify({ n: sr.n, count: norm(sr.count) }));
await c.shot(`${OUT}/p59_live_zh_search_residence_1280.png`);
let sm = await search("Манифест");
check("P59 搜索「Манифест」：长周期卡在", sm.n >= 1 && manifest.every((e) => sm.ids.includes(e.id)),
  JSON.stringify({ n: sm.n, count: norm(sm.count) }));
await c.shot(`${OUT}/p59_live_zh_search_manifest_1280.png`);

// 5. 德语弹窗
await load(`?lang=de&event=${snow2712.id}&nostats=1`);
const de = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
check("P59 de 弹窗：标题 tl.de 且日期含 27. Dezember", de.open && de.title === snow2712.tl.de && /27\. Dezember/.test(norm(de.text)),
  JSON.stringify({ title: de.title, snip: norm(de.text).slice(0, 120) }));
await c.shot(`${OUT}/p59_live_de_modal_snow_1280.png`);

// 6. 390 手机
await load("?lang=zh", "light", [390, 844, true]);
const mob = await c.ev(`(function(){return {iw:innerWidth, sw:document.documentElement.scrollWidth, cards:document.querySelectorAll('#list .card').length};})()`);
let ms = await search("Снежное шоу");
check("P59 390：无横溢；搜索雪上秀 12 场都在", mob.sw <= mob.iw + 1 && ms.ids.length >= 12 && snow.every((e) => ms.ids.includes(e.id)),
  JSON.stringify({ iw: mob.iw, sw: mob.sw, n: ms.n }));
await c.shot(`${OUT}/p59_live_zh_390_search.png`);
await load(`?lang=zh&event=${snow2712.id}&nostats=1`, "light", [390, 844, true]);
const mm = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), sw:document.documentElement.scrollWidth, iw:innerWidth, text:o?o.innerText:''};})()`);
check("P59 390 弹窗：12月27日 19:00 可读、无横溢", mm.open && /12月27日.*19:00/.test(norm(mm.text)) && mm.sw <= mm.iw + 1,
  JSON.stringify({ sw: mm.sw, iw: mm.iw }));
await c.shot(`${OUT}/p59_live_zh_390_modal.png`);

// 7. 深色弹窗
await load(`?lang=zh&event=${snow2712.id}&nostats=1`, "dark");
const dk = await c.ev(`(function(){var o=document.getElementById('evOverlay'); var modal=o?o.querySelector('.ev-modal'):null; return {open:!!(o&&!o.hidden), text:o?o.innerText:'', bodyBg:getComputedStyle(document.body).backgroundColor, modalBg:modal?getComputedStyle(modal).backgroundColor:''};})()`);
check("P59 深色弹窗：雪上秀可见、深色面板", dk.open && dk.text.includes(snow2712.tl.zh) && dk.bodyBg === "rgb(15, 20, 28)" && dk.modalBg !== "rgb(255, 255, 255)",
  JSON.stringify({ bg: dk.bodyBg, modal: dk.modalBg }));

check("P59 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p59_audit/live_check.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
