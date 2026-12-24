// P52 live check: 687 events / 685 cards; 10 displayed regional extras; Gomel "Танцуют все" & Vitebsk event searchable/openable.
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots_live"; fs.mkdirSync(OUT, { recursive: true });
const BASE = "https://byhd1.github.io/e/";
const GID = "5147884ae6abba3aa4ba";
const VID = "452196969b3e03e25257";
const EXTRA = JSON.parse(fs.readFileSync("src/extra_events.json", "utf8"));
const c = await connect();
let pass = 0, fail = 0; const fails = [];
const check = (n, ok, x = "") => { if (ok) { pass++; console.log("PASS", n, x); } else { fail++; fails.push(n); console.log("FAIL", n, x); } };
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();

await c.viewport(1280, 1000, false); await c.media("light");
await c.nav(`${BASE}?lang=zh&nostats=1&p52=${Date.now()}`);
await c.waitReady(); await sleep(700);

const base = await c.ev(`(function(){
  var ev=JSON.parse(document.getElementById('events-data').textContent);
  var nrm=function(s){return String(s||'').replace(/\\s+/g,' ').trim();};
  return {ev:ev.length, cards:document.querySelectorAll('#list .card').length,
    stats:nrm(document.querySelector('.hero-stats')?document.querySelector('.hero-stats').innerText:''),
    ids:ev.map(function(e){return e.id;}),
    kobrin:ev.filter(function(e){return (e.c||'').indexOf('Кобрин')>=0 || (e.v||'').indexOf('Кобрин')>=0;}).length,
    cities:document.getElementById('cities-data').textContent.indexOf('Кобрин')>=0};
})()`);
check("P52 live 活动 687 / 去重卡 685", base.ev === 687 && base.cards === 685, JSON.stringify({ ev: base.ev, cards: base.cards }));
check("P52 live 顶部统计显示 685", /685/.test(base.stats), norm(base.stats).slice(0, 120));
const present = EXTRA.filter(e => base.ids.includes(e.id));
const missing = EXTRA.filter(e => !base.ids.includes(e.id)).map(e => e.id);
check("P52 live 补录 11 条中 10 条展示、f9e505 被既有审核过滤", present.length === 10 && missing.length === 1 && missing[0].startsWith("f9e505a2"), JSON.stringify({ present: present.length, missing }));
check("P51 维捷布斯克活动保留 / Кобрин 城市可用", base.ids.includes(VID) && base.kobrin > 0 && base.cities, JSON.stringify({ vitebsk: base.ids.includes(VID), kobrin: base.kobrin, cities: base.cities }));
await c.shot(`${OUT}/p52_live_home_1280.png`);

await c.ev(`(function(){var q=document.getElementById('q'); q.value='Танцуют все'; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
await sleep(700);
const search = await c.ev(`(function(){
  var cs=[...document.querySelectorAll('#list .card')];
  return {n:cs.length, id:cs[0]?cs[0].getAttribute('data-id'):null,
    text: cs[0] ? cs[0].innerText.replace(/\\s+/g,' ').trim() : ''};
})()`);
check("P52 live 搜索 Танцуют все → 仅 1 条 Гомель 12-25 舞场", search.n === 1 && search.id === GID, JSON.stringify({ n: search.n, id: search.id }));
check("P52 live 卡片：大家跳舞吧 / 16:00–17:00 / Гомсельмаш / 免费", /大家跳舞吧/.test(search.text) && /16:00–17:00/.test(search.text) && /Гомсельмаш/.test(search.text) && /免费/.test(search.text), search.text.slice(0, 260));
await c.ev("window.scrollTo(0, Math.max(0, document.querySelector('#list .card').getBoundingClientRect().top + window.scrollY - 300)); true");
await sleep(250);
await c.shot(`${OUT}/p52_live_search_1280.png`);

await c.nav(`${BASE}?lang=zh&event=${GID}&nostats=1&p52=${Date.now()}`);
await c.waitReady(); await sleep(700);
const modal = await c.ev(`(function(){
  var o=document.getElementById('evOverlay');
  return {open:!!(o && !o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText.replace(/\\s+/g,' ').trim():''};
})()`);
check("P52 live 深链打开 Гомель 补录活动弹窗", modal.open && /大家跳舞吧/.test(modal.title), modal.title);
check("P52 live 弹窗：12-25 / 16:00–17:00 / Гомсельмаш / 免费 / 来源", /12月25日/.test(modal.text) && /16:00–17:00/.test(modal.text) && /Гомсельмаш/.test(modal.text) && /免费/.test(modal.text) && /Telegram/.test(modal.text), modal.text.slice(0, 320));
await c.shot(`${OUT}/p52_live_modal_1280.png`);

await c.nav(`${BASE}?lang=en&event=${GID}&nostats=1&p52=${Date.now()}`);
await c.waitReady(); await sleep(700);
const en = await c.ev(`(function(){var o=document.getElementById('evOverlay'); var h=document.getElementById('evTitle'); return {lang:document.documentElement.lang, open:!!(o&&!o.hidden), title:h?h.innerText:'', text:o?o.innerText.replace(/\\s+/g,' ').trim():''};})()`);
check("P52 live EN 弹窗本地化：标题非俄/中，含 16:00–17:00 & Free", en.lang === "en" && en.open && !/[А-Яа-я]/.test(en.title) && !/[\u4e00-\u9fff]/.test(en.title) && /16:00–17:00/.test(en.text) && /Free/i.test(en.text), en.title + " || " + en.text.slice(0, 140));
await c.shot(`${OUT}/p52_live_en_modal_1280.png`);

await c.viewport(390, 844, true); await c.media("light");
await c.nav(`${BASE}?lang=zh&event=${GID}&nostats=1&p52=${Date.now()}`);
await c.waitReady(); await sleep(700);
const m = await c.ev(`(function(){var o=document.getElementById('evOverlay');return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', docW:document.documentElement.scrollWidth, iw:innerWidth};})()`);
check("P52 live 390：Гомель 弹窗标题本地化且无横溢", m.open && /大家跳舞吧/.test(m.title) && m.docW <= m.iw + 1, JSON.stringify(m));
await c.shot(`${OUT}/p52_live_modal_390.png`);
check("P52 live 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
console.log(`P52 LIVE: ${pass}/${pass + fail} pass` + (fails.length ? `, fails: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);
