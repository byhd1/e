// P51 live check: 677 events; Vitebsk Christmas event (452196…) searchable, localized & openable.
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots_live"; fs.mkdirSync(OUT, { recursive: true });
const BASE = "https://byhd1.github.io/e/";
const EID = "452196969b3e03e25257";
const c = await connect();
let pass = 0, fail = 0; const fails = [];
const check = (n, ok, x = "") => { if (ok) { pass++; console.log("PASS", n, x); } else { fail++; fails.push(n); console.log("FAIL", n, x); } };
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();

await c.viewport(1280, 1000, false); await c.media("light");
await c.nav(`${BASE}?lang=zh&nostats=1&p51=${Date.now()}`);
await c.waitReady(); await sleep(600);

const base = await c.ev(`(function(){
  var ev=JSON.parse(document.getElementById('events-data').textContent);
  var nrm=function(s){return String(s||'').replace(/\\s+/g,' ').trim();};
  return {ev:ev.length, cards:document.querySelectorAll('#list .card').length,
    stats:nrm(document.querySelector('.hero-stats')?document.querySelector('.hero-stats').innerText:''),
    body:(document.getElementById('stats')||document.body).innerText.slice(0,600)};
})()`);
check("P51 live 活动数据 677 / 去重卡 675", base.ev === 677 && base.cards === 675, JSON.stringify({ ev: base.ev, cards: base.cards }));
check("P51 live 顶部统计显示去重后 675", /675/.test(base.stats) || /675/.test(base.body), norm(base.stats).slice(0, 120));

await c.ev(`(function(){var q=document.getElementById('q'); q.value='Рождеству'; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
await sleep(650);
const search = await c.ev(`(function(){
  var cs=[...document.querySelectorAll('#list .card')];
  return {n:cs.length, id:cs[0]?cs[0].getAttribute('data-id'):null,
    text: cs[0] ? cs[0].innerText.replace(/\\s+/g,' ').trim() : ''};
})()`);
check("P51 live 搜索 Рождеству → 仅 1 条维捷布斯克圣诞活动", search.n === 1 && search.id === EID, JSON.stringify({ n: search.n, id: search.id }));
check("P51 live 卡片标题/时间/场地/免费/来源", /圣诞节庆祝活动/.test(search.text) && /11:00–15:00, 18:00–20:00/.test(search.text) && /площадь Победы/.test(search.text) && /免费/.test(search.text), search.text.slice(0, 260));
await c.ev("window.scrollTo(0, Math.max(0, document.querySelector('#list .card').getBoundingClientRect().top + window.scrollY - 120)); true");
await sleep(250);
await c.shot(`${OUT}/p51_live_search_1280.png`);

await c.nav(`${BASE}?lang=zh&event=${EID}&nostats=1&p51=${Date.now()}`);
await c.waitReady(); await sleep(700);
const modal = await c.ev(`(function(){
  var o=document.getElementById('evOverlay');
  return {open:!!(o && !o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText.replace(/\\s+/g,' ').trim():''};
})()`);
check("P51 live 深链打开维捷布斯克活动弹窗", modal.open && /圣诞节庆祝活动/.test(modal.title), modal.title);
check("P51 live 弹窗含 12-25 / 11:00–15:00, 18:00–20:00 / площадь Победы / 免费", /12月25日/.test(modal.text) && /11:00–15:00, 18:00–20:00/.test(modal.text) && /площадь Победы/.test(modal.text) && /免费/.test(modal.text), modal.text.slice(0, 300));
await c.shot(`${OUT}/p51_live_modal_1280.png`);

await c.viewport(390, 844, true); await c.media("light");
await c.nav(`${BASE}?lang=zh&event=${EID}&nostats=1&p51=${Date.now()}`);
await c.waitReady(); await sleep(700);
const m = await c.ev(`(function(){var o=document.getElementById('evOverlay');return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', docW:document.documentElement.scrollWidth, iw:innerWidth};})()`);
check("P51 live 390：维捷布斯克弹窗本地化且无横溢", m.open && /圣诞节庆祝活动/.test(m.title) && m.docW <= m.iw + 1, JSON.stringify(m));
await c.shot(`${OUT}/p51_live_modal_390.png`);
check("P51 live 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
console.log(`P51 LIVE: ${pass}/${pass + fail} pass` + (fails.length ? `, fails: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);
