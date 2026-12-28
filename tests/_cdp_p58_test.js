// P58 · 布列斯特 12-27~30 三类活动 CDP 测试
// 覆盖：home raw 722 / 718 卡 / hero 718·718·38、旧自动条 3c84 被替换、搜索、12-27 默认可见、
// 年货集市/列宁广场弹窗、de 标题、390 无横溢、深色、0 JS 错误
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const BY = new Map(EV.map((e) => [e.id, e]));
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });

const P58_ALL = ["993e1b49ed410763afad", "d264369cbf378d7a7806", "510dd0675495385f1e52", "0ea3d7ebe59afbfbdc56",
  "e2918938144522b19647", "c5865a13a1f68495733e", "03fdbc177f37a31da5dd", "48c8b925cc8cfbc561f1",
  "d1d166dc476ae8ef2975", "a86c0a2cbe940ee40e8d", "345751cd49b26909a5ef", "f077d24a73eed8a79ac2"];
const P58 = P58_ALL.filter((id) => BY.has(id));  // P61 后 12-27 的 3 场已过期，余 9 条
const CITY_MASTERS = P58_ALL.slice(4, 8).filter((id) => BY.has(id));
const OLD_AUTO = "3c84d092b3d50649da81";
const FAIR = "d264369cbf378d7a7806";   // 12-28 集市
const LENIN = "a86c0a2cbe940ee40e8d";  // 12-28 列宁广场
const E = (id) => BY.get(id);
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();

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
  await sleep(650);
  return c.ev(`(function(){var cards=[].map.call(document.querySelectorAll('#list .card'),function(e){return e.getAttribute('data-id');}); return {n:cards.length, ids:cards, count:(document.getElementById('countLine')||{}).innerText||'', docW:document.documentElement.scrollWidth, iw:innerWidth};})()`);
}

// 1. 首页：raw 722 / 718 卡 / hero 718·718·38；12 条 P58 全在；旧自动 3c84 不在
await load("?lang=zh");
const home = await c.ev(`(function(){
  var raw=JSON.parse(document.getElementById('events-data').textContent||'[]');
  var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();});
  var ids=raw.map(function(e){return e.id;});
  return {raw:raw.length, cards:document.querySelectorAll('#list .card').length, hero:hs, count:(document.getElementById('countLine')||{}).innerText||'',
    p58:ids.filter(function(x){return ${JSON.stringify(P58)}.indexOf(x)>=0;}).length, old:ids.indexOf(${JSON.stringify(OLD_AUTO)})>=0,
    zh:raw.filter(function(e){return e.id==${JSON.stringify(FAIR)};})[0].tl.zh};
})()`);
check("P58 首页：raw 722 / DOM 718 / hero 718·718·38，countLine 一致",
  home.raw === 722 && home.cards === 718 && home.hero[0] === "718" && home.hero[1] === "718" && home.hero[2] === "38" && home.count.includes("718"),
  JSON.stringify(home));
check("P58 首页：剩余 P58 均在 EV（12-27 过期后 9 条）、旧自动 3c84 已被替换、中文标题正确",
  home.p58 === P58.length && P58.length >= 8 && home.old === false && home.zh === "果戈里街新年集市", JSON.stringify({ p58: home.p58, expect: P58.length, old: home.old, zh: home.zh }));
await c.shot(`${OUT}/p58_zh_home_1280.png`);

// 2. 搜索「Город мастеров」→ P58 的 4 条都在
let s = await search("Город мастеров");
check("P58 搜索「Город мастеров」：仍有效的 P58 条目都在，有结果",
  CITY_MASTERS.every((id) => s.ids.includes(id)) && s.n >= CITY_MASTERS.length, JSON.stringify({ n: s.n, ids: s.ids.slice(0, 10), count: norm(s.count) }));
await c.shot(`${OUT}/p58_zh_search_1280.png`);

// 3. 12-28 集市深链弹窗：标题、日期、时间、原文、地址
await load(`?lang=zh&event=${FAIR}&nostats=1`);
const m = await c.ev(`(function(){var o=document.getElementById('evOverlay'); if(!o) return {open:false}; return {open:!o.hidden, title:(document.getElementById('evTitle')||{}).innerText||'', text:o.innerText||''};})()`);
check("P58 集市弹窗：标题/12月28日 周一/11:00–20:00/地址/原文",
  m.open && m.title === "果戈里街新年集市" && /12月28日.*周一.*11:00–20:00/.test(norm(m.text)) &&
  m.text.includes("торговые ряды от Советской до Куйбышева") && m.text.includes("27–30 декабря, 11:00–20:00"),
  JSON.stringify({ open: m.open, title: m.title, snip: norm(m.text).slice(0, 280) }));
await c.shot(`${OUT}/p58_zh_modal_fair_1280.png`);

// 4. 12-28 列宁广场深链弹窗：时间待定
await load(`?lang=zh&event=${LENIN}&nostats=1`);
const ml = await c.ev(`(function(){var o=document.getElementById('evOverlay'); if(!o) return {open:false}; return {open:!o.hidden, title:(document.getElementById('evTitle')||{}).innerText||'', text:o.innerText||''};})()`);
check("P58 列宁广场弹窗：标题/12月28日 周一/时间待定/площадь Ленина",
  ml.open && ml.title === "列宁广场新年活动场地" && /12月28日.*周一/.test(norm(ml.text)) && ml.text.includes("时间待定") && ml.text.includes("площадь Ленина"),
  JSON.stringify({ open: ml.open, title: ml.title, snip: norm(ml.text).slice(0, 220) }));
await c.shot(`${OUT}/p58_zh_modal_lenin_1280.png`);

// 5. 德语：标题用 tl.de，日期 28. Dezember，原文保留
await load(`?lang=de&event=${FAIR}&nostats=1`);
const de = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
check("P58 de 弹窗：标题用 tl.de，日期含 28. Dezember，原文在",
  de.open && de.title === E(FAIR).tl.de && /28\. Dezember/.test(norm(de.text)) && de.text.includes("торговые ряды"), JSON.stringify({ title: de.title, snip: norm(de.text).slice(0, 120) }));
await c.shot(`${OUT}/p58_de_modal_fair_1280.png`);

// 6. 390 手机：718 卡无横溢；搜索 Гоголя 有 P58；弹窗可读
await load("?lang=zh", "light", [390, 844, true]);
const mob = await c.ev(`(function(){return {iw:innerWidth, sw:document.documentElement.scrollWidth, cards:document.querySelectorAll('#list .card').length, hero:[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();})};})()`);
let ms = await search("Гоголя");
check("P58 390：718 卡 / hero 718 / 无横溢；搜索 Гоголя 含 P58 多条",
  mob.sw <= mob.iw + 1 && mob.cards === 718 && mob.hero[0] === "718" && ms.n >= 7 && P58.filter((id) => ms.ids.includes(id)).length >= 6,
  JSON.stringify({ iw: mob.iw, sw: mob.sw, cards: mob.cards, n: ms.n }));
await c.shot(`${OUT}/p58_zh_390_search.png`);
await load(`?lang=zh&event=${FAIR}&nostats=1`, "light", [390, 844, true]);
const mm = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), sw:document.documentElement.scrollWidth, iw:innerWidth, text:o?o.innerText:''};})()`);
check("P58 390 弹窗：标题/12月28日/11:00–20:00 原文可见、无横溢",
  mm.open && mm.text.includes("果戈里街新年集市") && /12月28日.*周一/.test(norm(mm.text)) && mm.text.includes("11:00–20:00") && mm.sw <= mm.iw + 1,
  JSON.stringify({ sw: mm.sw, iw: mm.iw }));
await c.shot(`${OUT}/p58_zh_390_modal.png`);

// 7. 深色弹窗
await load(`?lang=zh&event=${FAIR}&nostats=1`, "dark", [1280, 1000, false]);
const dk = await c.ev(`(function(){var o=document.getElementById('evOverlay'); var modal=o?o.querySelector('.ev-modal'):null; return {open:!!(o&&!o.hidden), text:o?o.innerText:'', bodyBg:getComputedStyle(document.body).backgroundColor, modalBg:modal?getComputedStyle(modal).backgroundColor:''};})()`);
check("P58 深色：集市弹窗可见、深色面板",
  dk.open && dk.text.includes("果戈里街新年集市") && dk.bodyBg === "rgb(15, 20, 28)" && dk.modalBg !== "rgb(255, 255, 255)",
  JSON.stringify({ bg: dk.bodyBg, modal: dk.modalBg }));
await c.shot(`${OUT}/p58_zh_modal_dark_1280.png`);

check("P58 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p58_audit/cdp_p58_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
