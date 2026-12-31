// P59 recurrence backfill · P60 后语义：雪上秀/迪纳摩/Манифест 已折叠为“持续多日”区间卡
// 覆盖：区间数据（12-26..01-07 19:00 原始时段保留在来源/描述）、Манифест 长区间、德莫罗兹 10 场、搜索、弹窗、390、深色、0 JS 错
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const baseOf = (u) => String(u || "").split("#")[0].replace(/\/+$/, "");
const byBase = (u) => EV.filter((e) => baseOf(e.u) === u);
const SNOW = "https://t.me/minsk_gl/21688";
const MANIFEST = "https://t.me/minsk_gl/21493";
const RESIDENCE = "https://t.me/gomel/18146";
const snow = EV.find((e) => e.id === "f9c78674206a71e2ac5d");
const res = byBase(RESIDENCE).sort((a, b) => a.d.localeCompare(b.d));
const todayMin = new Date(Date.now() + 3 * 3600 * 1000).toISOString().slice(0, 10);
const resFuture = res.filter((e) => (e.d || "") >= todayMin);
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

// 1. 数据层：P59 回填的重复日程在 P60 合并为区间；原先手工 4 周六（只剩 2 个未来）不重复
const snowRows = byBase(SNOW), manRows = byBase(MANIFEST);
check("P59→P60 数据：雪上秀并成 1 张区间卡 12-26..01-07（来源时段 19:00）",
  snowRows.length === 1 && snowRows[0].sd === "2026-12-26" && snowRows[0].d === "2027-01-07" && snowRows[0].e === "2027-01-07",
  JSON.stringify({ n: snowRows.length, sd: snowRows[0].sd, d: snowRows[0].d }));
check("P59→P60 数据：Манифест 仍 1 张长周期卡 12-19..01-17",
  manRows.length === 1 && manRows[0].sd === "2026-12-19" && manRows[0].d === "2027-01-17",
  JSON.stringify({ n: manRows.length, sd: manRows[0].sd, d: manRows[0].d }));
check("P59→P60 数据：Резиденция Деда Мороза 9 场（12-31..01-13；P61 周期补全后）",
  res.length === 9 && res[0].d === "2026-12-31" && res[res.length - 1].d === "2027-01-13",
  JSON.stringify({ n: res.length, first: res[0].d, last: res[res.length - 1].d }));
const greens = EV.filter((e) => /Зелёной гавани/i.test(e.u || "") || /зелёной гавани/i.test(e.t || ""));
check("P59→P60 数据：绿港仅剩未来 2 场（手工 extras，不重复；过期 2 场已不显示）", greens.length === 2, JSON.stringify({ n: greens.length, d: greens.map((e) => e.d) }));

// 2. 搜索雪上秀：1 张（P61 新标题），multi 自动展开 1 条，雪上秀卡片可见且区间文本正确
await load("?lang=zh");
await c.ev(`(function(){var q=document.getElementById('q'); q.value='Снежное шоу'; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
await sleep(700);
const ss = await c.ev(`(function(){var dm=document.querySelector('#list .day-multi'); var snow=document.querySelector('#list .card[data-id="f9c78674206a71e2ac5d"]'); return {cards:document.querySelectorAll('#list .card').length, dm:!!dm, open:!!(dm&&dm.hasAttribute('open')), n:dm?dm.querySelectorAll('.card').length:0, hasSnow:!!snow, inMulti:!!(snow&&snow.closest('.day-multi')), text:snow?(snow.textContent||'').replace(/\\s+/g,' ').trim():'', sw:document.documentElement.scrollWidth, iw:innerWidth};})()`);
check("P59→P60 雪上秀搜索：1 张卡（P61 新标题后无其他匹配；单卡不触发 multi 横幅）",
  ss.cards === 1 && ss.hasSnow && /12月26日.*1月7日/.test(norm(ss.text)) && /全天\/多日/.test(norm(ss.text)),
  JSON.stringify({ cards: ss.cards, open: ss.open, n: ss.n, text: norm(ss.text).slice(0, 160) }));
await c.shot(`${OUT}/p59_zh_search_snow_1280.png`);

// 3. 雪上秀弹窗（深链）
await load(`?lang=zh&event=${snow.id}&nostats=1`);
const m = await c.ev(`(function(){var o=document.getElementById('evOverlay'); if(!o) return {open:false}; return {open:getComputedStyle(o).display!=='none', title:(document.getElementById('evTitle')||{}).innerText||'', text:o.innerText||''};})()`);
check("P59→P60 雪上秀弹窗：中文标题、12月26日 – 1月7日 · 全天/多日、描述保留 19:00",
  m.open && m.title === snow.tl.zh && /12月26日.*1月7日/.test(norm(m.text)) && /全天\/多日/.test(norm(m.text)) && /19:00/.test(m.text),
  JSON.stringify({ open: m.open, title: m.title, date: norm(m.text).includes("12月26日 – 1月7日"), desc19: /19:00/.test(m.text) }));
await c.shot(`${OUT}/p59_zh_modal_snow_1280.png`);

// 4. 搜索 Резиденция：P61 周期补全后 9 个未来日期都在（<7 天不折叠为区间）
await c.ev(`(function(){var q=document.getElementById('q'); q.value='Резиденция Деда Мороза'; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
await sleep(700);
const sr = await c.ev(`(function(){return {ids:[].map.call(document.querySelectorAll('#list .card'),function(x){return x.getAttribute('data-id')||'';}), count:((document.getElementById('countLine')||{}).innerText||'')};})()`);
check("P59→P60 搜索「Резиденция Деда Мороза」：未来场次都在（跨年后 12-31 过期不显示；<7 天不折）", sr.ids.length >= 9 && resFuture.length >= 1 && resFuture.every((e) => sr.ids.includes(e.id)),
  JSON.stringify({ n: sr.ids.length, future: resFuture.length, count: norm(sr.count) }));
await c.shot(`${OUT}/p59_zh_search_residence_1280.png`);

// 5. 德语弹窗
await load(`?lang=de&event=${snow.id}&nostats=1`);
const de = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&getComputedStyle(o).display!=='none'), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
check("P59→P60 de 弹窗：标题 tl.de 且日期含 26. Dezember / 7. Januar", de.open && de.title === snow.tl.de && /26\. Dezember/.test(norm(de.text)) && /7\. Januar/.test(norm(de.text)),
  JSON.stringify({ title: de.title, snip: norm(de.text).slice(0, 140) }));
await c.shot(`${OUT}/p59_de_modal_snow_1280.png`);

// 6. 390 手机
await load(`?lang=zh&event=${snow.id}&nostats=1`, "light", [390, 844, true]);
const mm = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&getComputedStyle(o).display!=='none'), sw:document.documentElement.scrollWidth, iw:innerWidth, text:o?o.innerText:''};})()`);
check("P59→P60 390 弹窗：区间日期可读、无横溢", mm.open && /12月26日.*1月7日/.test(norm(mm.text)) && mm.sw <= mm.iw + 1,
  JSON.stringify({ sw: mm.sw, iw: mm.iw }));
await c.shot(`${OUT}/p59_zh_390_modal.png`);

// 7. 深色
await load(`?lang=zh&event=${snow.id}&nostats=1`, "dark");
const dk = await c.ev(`(function(){var o=document.getElementById('evOverlay'); var modal=o?o.querySelector('.ev-modal'):null; return {open:!!(o&&getComputedStyle(o).display!=='none'), text:o?o.innerText:'', bodyBg:getComputedStyle(document.body).backgroundColor, modalBg:modal?getComputedStyle(modal).backgroundColor:''};})()`);
check("P59→P60 深色弹窗：雪上秀区间可见、深色面板", dk.open && dk.text.includes(snow.tl.zh) && dk.bodyBg === "rgb(15, 20, 28)" && dk.modalBg !== "rgb(255, 255, 255)",
  JSON.stringify({ bg: dk.bodyBg, modal: dk.modalBg }));

check("P59→P60 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p59_audit/cdp_p59_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
