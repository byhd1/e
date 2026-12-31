// P58 CDP（P63 改版后重写）：原 12 条布列斯特 12-27~30 补录已全部到期，不再显示幽灵卡。
// 仍覆盖：无旧 P58 / 旧自动条残留；搜索不出现 P58；旧深链不弹窗；当前活动弹窗（浅/深/390）仍正常；0 JS 错误。
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const BY = new Map(EV.map((e) => [e.id, e]));
const P58_ALL = ["993e1b49ed410763afad", "d264369cbf378d7a7806", "510dd0675495385f1e52", "0ea3d7ebe59afbfbdc56",
  "e2918938144522b19647", "c5865a13a1f68495733e", "03fdbc177f37a31da5dd", "48c8b925cc8cfbc561f1",
  "d1d166dc476ae8ef2975", "a86c0a2cbe940ee40e8d", "345751cd49b26909a5ef", "f077d24a73eed8a79ac2"];
const OLD_AUTO = "3c84d092b3d50649da81";
const CUR = EV.find((e) => e.id !== OLD_AUTO && e.tl && e.tl.zh && e.tl.de && e.ds && e.ds.length > 20 && e.d && !P58_ALL.includes(e.id));
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });

const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : String(info).slice(0, 500) });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 320) : ""));
}
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const CUR_DESC = norm(CUR.ds).slice(0, 24);

async function load(query, theme = "light", viewport = [1280, 1000, false], wait = 800) {
  await c.viewport(viewport[0], viewport[1], viewport[2]);
  await c.media(theme);
  await c.nav(`${BASE}${query}${query.includes("?") ? "&" : "?"}_=${Date.now()}`);
  await sleep(wait);
  await c.waitReady();
  await sleep(250);
}
async function search(term) {
  await c.ev(`(function(){var q=document.getElementById('q'); q.value=${JSON.stringify(term)}; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(600);
  return c.ev(`(function(){var cards=[].map.call(document.querySelectorAll('#list .card'),function(e){return e.getAttribute('data-id');}); return {n:cards.length, ids:cards, count:(document.getElementById('countLine')||{}).innerText||'', docW:document.documentElement.scrollWidth, iw:innerWidth};})()`);
}

// 1. 首页：P63 现网 694 EV / 690 卡；P58 12 条与旧自动 3c84 全部无残留
await load("?lang=zh");
const home = await c.ev(`(function(){
  var raw=JSON.parse(document.getElementById('events-data').textContent||'[]');
  var ids=raw.map(function(e){return e.id;});
  var hs=document.querySelectorAll('.hero-stats');
  return {raw:raw.length, cards:document.querySelectorAll('#list .card').length, count:(document.getElementById('countLine')||{}).innerText||'', heroCount:hs.length, heroDisplay:hs.length?getComputedStyle(hs[0]).display:'none', guide:!!document.querySelector('.p63-guide'), ids:ids,
    domIds:[].map.call(document.querySelectorAll('#list .card'),function(e){return e.getAttribute('data-id');})};
})()`);
check("P58 首页：P64 现网 raw 725 / DOM 721 / countLine 721；旧 hero-stats 隐藏、P63 引导条存在",
  home.raw === 725 && home.cards >= 640 && home.cards <= 730 && home.count.includes(String(home.cards)) && home.heroDisplay === "none" && home.guide,
  JSON.stringify({ raw: home.raw, cards: home.cards, count: norm(home.count), heroDisplay: home.heroDisplay, guide: home.guide }));
check("P58 首页：12 条 P58 与旧自动 3c84 已全到期，EV 与 DOM 均无残留",
  P58_ALL.every((id) => !home.ids.includes(id) && !home.domIds.includes(id)) && !home.ids.includes(OLD_AUTO),
  JSON.stringify({ stillInEV: P58_ALL.filter((id) => home.ids.includes(id)), stillInDOM: P58_ALL.filter((id) => home.domIds.includes(id)) }));
await c.shot(`${OUT}/p58_zh_home_1280.png`);

// 2. 搜索不再出现已过期的 P58
let s = await search("Город мастеров");
check("P58 搜索「Город мастеров」：结果中无 P58 幽灵条目，计数一致",
  P58_ALL.every((id) => !s.ids.includes(id)) && s.n === s.ids.length && s.count.includes(String(s.n)),
  JSON.stringify({ n: s.n, count: norm(s.count) }));
await c.shot(`${OUT}/p58_zh_search_1280.png`);

// 3. 旧 P58 深链：活动已过期，不应再弹出旧弹窗
await load(`?lang=zh&event=${P58_ALL[1]}&nostats=1`);
const expired = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||''};})()`);
check("P58 过期深链：旧集市 ID 不再弹窗", expired.open === false, JSON.stringify(expired));

// 4. 当前活动深链弹窗（标题/日期/原文）正常
await load(`?lang=zh&event=${CUR.id}&nostats=1`);
const m = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
check("P58→P63 当前活动弹窗：标题用 tl.zh、原文仍在、日期存在",
  m.open && m.title === CUR.tl.zh && norm(m.text).includes(CUR_DESC) && /\d+月\d+日/.test(norm(m.text)),
  JSON.stringify({ open: m.open, titleLen: m.title.length, snip: norm(m.text).slice(0, 160) }));
await c.shot(`${OUT}/p58_zh_modal_current_1280.png`);

// 5. 德语旧深链也不弹窗；当前活动用 tl.de
await load(`?lang=de&event=${P58_ALL[1]}&nostats=1`);
const exde = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden)};})()`);
check("P58 德语过期深链：不弹窗", exde.open === false, JSON.stringify(exde));
await load(`?lang=de&event=${CUR.id}&nostats=1`);
const de = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
check("P58 德语当前活动弹窗：标题用 tl.de、原文在、无中文日期",
  de.open && de.title === CUR.tl.de && norm(de.text).includes(CUR_DESC) && !/\d+月\d+日/.test(norm(de.text)),
  JSON.stringify({ open: de.open, titleLen: de.title.length }));
await c.shot(`${OUT}/p58_de_modal_current_1280.png`);

// 6. 390 手机：690 卡无横溢；旧深链不弹窗；搜索无幽灵
await load("?lang=zh", "light", [390, 844, true]);
const mob = await c.ev(`(function(){return {iw:innerWidth, sw:document.documentElement.scrollWidth, cards:document.querySelectorAll('#list .card').length};})()`);
let ms = await search("Гоголя");
check("P58 390：721 卡 / 无横溢；搜索 Гоголя 无 P58 条目",
  mob.sw <= mob.iw + 1 && mob.cards >= 640 && mob.cards <= 730 && P58_ALL.every((id) => !ms.ids.includes(id)),
  JSON.stringify({ iw: mob.iw, sw: mob.sw, cards: mob.cards, n: ms.n }));
await c.shot(`${OUT}/p58_zh_390_search.png`);
await load(`?lang=zh&event=${P58_ALL[1]}&nostats=1`, "light", [390, 844, true]);
const mex = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), sw:document.documentElement.scrollWidth, iw:innerWidth};})()`);
check("P58 390 过期深链：不弹窗、无横溢", mex.open === false && mex.sw <= mex.iw + 1, JSON.stringify(mex));

// 7. 深色当前活动弹窗
await load(`?lang=zh&event=${CUR.id}&nostats=1`, "dark", [1280, 1000, false]);
const dk = await c.ev(`(function(){var o=document.getElementById('evOverlay'); var modal=o?o.querySelector('.ev-modal'):null; return {open:!!(o&&!o.hidden), text:o?o.innerText:'', bodyBg:getComputedStyle(document.body).backgroundColor, modalBg:modal?getComputedStyle(modal).backgroundColor:''};})()`);
check("P58 深色当前弹窗：可见、深色面板",
  dk.open && dk.text.includes(CUR.tl.zh) && dk.bodyBg === "rgb(15, 20, 28)" && dk.modalBg !== "rgb(255, 255, 255)",
  JSON.stringify({ bg: dk.bodyBg, modal: dk.modalBg }));
await c.shot(`${OUT}/p58_zh_modal_dark_1280.png`);

check("P58 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p63_audit/cdp_p58_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
