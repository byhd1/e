// P53 · 2026-12-25 缺失活动补录 CDP 测试（教堂礼拜 7 场 + 斯大林防线官邸 + 维捷布斯克/戈梅利）
// 覆盖：722 卡片/首屏 722·722 一致、搜索发现、弹窗时刻表/票价/地址/原文、de 标题、390 无横溢、深色、0 JS 错误
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const BY = new Map(EV.map((e) => [e.id, e]));
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });

const CHURCH = "6b1cfd5f2ac35f69f352"; // 自由广场总主教座堂
const STALIN = "24927674506f4f3c865b"; // Линия Сталина
const CHURCH_IDS = [
  "6b1cfd5f2ac35f69f352", "d4a071b18cea0d478841", "5703e535d01754fe7305",
  "9a2b95ae0dc77dbb442e", "3b6a5e51333d5004a5bc", "12105bece31f5c8ad2c7",
  "819aa1bfa0bae3f8832e", "d7348e2ace2216edfa3c", "c6e952e3e64a68b21f90",
];
const E = (id) => BY.get(id);
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();

const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : String(info).slice(0, 400) });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 300) : ""));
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
  return c.ev(`(function(){return {n:document.querySelectorAll('#list .card').length, titles:[].map.call(document.querySelectorAll('#list .card .card-title'),function(e){return e.textContent.trim();}), count:(document.getElementById('countLine')||{}).textContent||''};})()`);
}

async function closeModal() {
  await c.ev("(document.getElementById('evClose')||{click:function(){}}).click(); true");
  await sleep(350);
}

// ---------- 1. 首页计数：P55 基准 raw 709 / DOM 707 / hero 707·707 ----------
await load("?lang=zh");
const home = await c.ev(`(function(){
  var raw=JSON.parse(document.getElementById('events-data').textContent||'[]');
  var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();});
  return {raw:raw.length, cards:document.querySelectorAll('#list .card').length, hero:hs,
    count:(document.getElementById('countLine')||{}).innerText||'',
    firstHead:(document.querySelector('#list .day-head')||{}).innerText||'',
    church:!!document.querySelector('#list .card[data-id="${CHURCH}"]'),
    stalin:!!document.querySelector('#list .card[data-id="${STALIN}"]')};
})()`);
check("P53 首页：raw 709 / hero 动态·707·38 / upcoming 与 DOM 一致",
  home.raw === 709 && home.hero[1] === "707" && home.hero[2] === "38" && home.hero[0] === String(home.cards) && home.cards >= 650 && home.cards <= 707,
  JSON.stringify(home.hero));
check("P53 首页：countLine 与动态 hero 一致；12-25 教堂已到期，斯大林防线仍在", home.count.includes(home.hero[0]) && home.firstHead.includes("个活动") && !home.church && home.stalin, JSON.stringify({ count: home.count, head: home.firstHead.slice(0, 50), church: home.church, stalin: home.stalin }));
await c.shot(`${OUT}/p53_zh_home_1280.png`);

// ---------- 2. 搜索发现：7 场教堂 + 2 城 + 斯大林防线 ----------
let s = await search("Рождественские");
check("P53 搜索「Рождественские」：P55 时点 12-25 教堂已到期，仍有当前结果", s.n >= 1 && s.n === s.titles.length, JSON.stringify({ n: s.n, titles: s.titles.slice(0, 6) }));
await c.shot(`${OUT}/p53_zh_search_church_1280.png`);
s = await search("Сталина");
const stTitle = E(STALIN).tl.zh;
const stCard = await c.ev(`(function(){var c=document.querySelector('#list .card[data-id="${STALIN}"]'); return c ? c.innerText : '';})()`);
check("P53 搜索「Сталина」：「斯大林防线」官邸卡片在结果中，含 10:00–17:00 / 15–25 BYN / 地址",
  s.n >= 1 && s.titles.indexOf(stTitle) >= 0 && /10:00.?17:00/.test(stCard) && stCard.includes("15–25 BYN") && stCard.includes("Лошаны"),
  JSON.stringify({ n: s.n, t: s.titles[0], card: norm(stCard).slice(0, 220) }));
await c.shot(`${OUT}/p53_zh_search_stalin_1280.png`);

// 打开斯大林防线弹窗
await c.ev(`(function(){var a=document.querySelector('#list .card[data-id="${STALIN}"] .card-title'); if(a) a.click(); return true;})()`);
await sleep(700);
let m = await c.ev(`(function(){var o=document.getElementById('evOverlay'); if(!o||o.hidden) return {open:false}; var m=o.querySelector('.ev-modal')||o; return {open:true, title:(document.getElementById('evTitle')||{}).innerText||'', text:m.innerText||'', bg:getComputedStyle(document.body).backgroundColor};})()`);
check("P53 斯大林防线弹窗：标题/时间/票价/地址/Т-50/11:00 原文均在",
  m.open && m.title === stTitle && /10:00.?17:00/.test(m.text) && m.text.includes("15–25 BYN") && m.text.includes("Лошаны") && m.text.includes("Т-50") && m.text.includes("11:00") && m.text.includes("Линия Сталина"),
  JSON.stringify({ title: m.title, hasT50: m.text.includes("Т-50"), snippet: norm(m.text).slice(0, 240) }));
await c.shot(`${OUT}/p53_zh_modal_stalin_1280.png`);
await closeModal();

// ---------- 3. P55 时点：7 场 12-25 教堂已到期，不再出现在数据/卡片，深链不再打开 ----------
await load(`?lang=zh&event=${CHURCH}&nostats=1`);
let ov = await c.ev(`(function(){var o=document.getElementById('evOverlay');return !!(o&&!o.hidden);})()`);
const goneIds = CHURCH_IDS.filter((id) => BY.has(id));
check("P53 教堂 12-25 到期：7 场不再在数据/卡片中，旧深链不弹窗", goneIds.length === 0 && !ov, JSON.stringify({ gone: goneIds, ov }));

// ---------- 4. de 标题已翻译 ----------
await load(`?lang=de&event=${STALIN}&nostats=1`);
let de = await c.ev(`(function(){var o=document.getElementById('evOverlay');return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:(o||{}).innerText||''};})()`);
check("P53 de 弹窗：斯大林防线标题德语化，票价/时间/地址保留",
  de.open && de.title === E(STALIN).tl.de && de.title.includes("Stalin-Linie") && de.text.includes("15–25 BYN") && /10:00.?17:00/.test(de.text) && de.text.includes("Лошаны"),
  JSON.stringify({ title: de.title, has: de.text.includes("15–25 BYN") }));

// ---------- 5. 390 手机：无横溢 / 搜索仍能找到斯大林防线 / 深链弹窗正常 ----------
await load("?lang=zh", "light", [390, 844, true]);
const mob = await c.ev(`(function(){return {iw:innerWidth,sw:document.documentElement.scrollWidth, cards:document.querySelectorAll('#list .card').length, hero:[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();})};})()`);
let ms = await search("Сталина");
check("P53 390：upcoming=DOM、hero 707·38、无横向溢出；搜索「Сталина」命中官邸", mob.sw <= mob.iw + 1 && mob.hero[0] === String(mob.cards) && mob.hero[1] === "707" && mob.hero[2] === "38" && mob.cards >= 650 && mob.cards <= 707 && ms.n >= 1 && ms.titles.indexOf(stTitle) >= 0, JSON.stringify({ mob, n: ms.n }));
await c.shot(`${OUT}/p53_zh_390_search.png`);
await load(`?lang=zh&event=${STALIN}&nostats=1`, "light", [390, 844, true]);
const mm = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), sw:document.documentElement.scrollWidth, iw:innerWidth, text:o?o.innerText:''};})()`);
check("P53 390 弹窗：斯大林防线时间/票价可见、无横向溢出", mm.open && mm.text.includes("11:00") && mm.text.includes("15–25 BYN") && mm.sw <= mm.iw + 1, JSON.stringify({ sw: mm.sw, iw: mm.iw }));
await c.shot(`${OUT}/p53_zh_390_modal.png`);

// ---------- 6. 深色模式：斯大林防线弹窗可读、面板深色 ----------
await load(`?lang=zh&event=${STALIN}&nostats=1`, "dark", [1280, 1000, false]);
const dk = await c.ev(`(function(){var o=document.getElementById('evOverlay'); var modal=o?o.querySelector('.ev-modal'):null; return {open:!!(o&&!o.hidden), text:o?o.innerText:'', bodyBg:getComputedStyle(document.body).backgroundColor, modalBg:modal?getComputedStyle(modal).backgroundColor:''};})()`);
check("P53 深色：斯大林防线弹窗时间/票价可见、深色面板无白块", dk.open && dk.text.includes("11:00") && dk.text.includes("15–25 BYN") && dk.text.includes("Линия Сталина") && dk.bodyBg === "rgb(15, 20, 28)" && dk.modalBg !== "rgb(255, 255, 255)", JSON.stringify({ bg: dk.bodyBg, modalBg: dk.modalBg }));
await c.shot(`${OUT}/p53_zh_modal_church_dark_1280.png`);

// ---------- 7. 无 JS 运行时错误 ----------
check("P53 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p53_audit/cdp_p53_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
