// P53 live check: 702 events / 700 cards; 10 new Christmas extras (7 Minsk churches + 3 other cities + Stalin Line residence); all localized.
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots_live"; fs.mkdirSync(OUT, { recursive: true });
const BASE = "https://byhd1.github.io/e/";
const CHURCH = "6b1cfd5f2ac35f69f352";
const STALIN = "24927674506f4f3c865b";
const P53 = ["6b1cfd5f2ac35f69f352", "d4a071b18cea0d478841", "5703e535d01754fe7305", "9a2b95ae0dc77dbb442e",
  "3b6a5e51333d5004a5bc", "12105bece31f5c8ad2c7", "819aa1bfa0bae3f8832e", "24927674506f4f3c865b",
  "d7348e2ace2216edfa3c", "c6e952e3e64a68b21f90"];
const CHURCHES = ["6b1cfd5f2ac35f69f352", "d4a071b18cea0d478841", "5703e535d01754fe7305", "9a2b95ae0dc77dbb442e",
  "3b6a5e51333d5004a5bc", "12105bece31f5c8ad2c7", "819aa1bfa0bae3f8832e", "d7348e2ace2216edfa3c", "c6e952e3e64a68b21f90"];
const raw = JSON.parse(fs.readFileSync("docs/data.json", "utf8"));
const LOCAL = Array.isArray(raw) ? raw : (raw.events || []);
const LT = Object.fromEntries(LOCAL.map(e => [e.id, e]));
const c = await connect();
let pass = 0, fail = 0; const fails = [];
const check = (n, ok, x = "") => { if (ok) { pass++; console.log("PASS", n, x); } else { fail++; fails.push(n); console.log("FAIL", n, x); } };
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();

async function search(term) {
  await c.ev(`(function(){var q=document.getElementById('q'); q.value=${JSON.stringify(term)}; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(700);
  return c.ev(`(function(){var cs=[...document.querySelectorAll('#list .card')]; return {n:cs.length, ids:cs.map(function(x){return x.getAttribute('data-id');}), titles:cs.map(function(x){return (x.querySelector('.card-title')||{}).innerText||'';}), count:(document.getElementById('countLine')||{}).innerText||''};})()`);
}

await c.viewport(1280, 1000, false); await c.media("light");
await c.nav(`${BASE}?lang=zh&nostats=1&p53=${Date.now()}`);
await c.waitReady(); await sleep(800);
const base = await c.ev(`(function(){
  var ev=JSON.parse(document.getElementById('events-data').textContent);
  var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();});
  var dm=[].map.call(document.querySelectorAll('#list .day-multi'),function(d){return (d.querySelector('.de-count')||{}).innerText||'';});
  return {ev:ev.length, cards:document.querySelectorAll('#list .card').length, hs:hs,
    count:(document.getElementById('countLine')||{}).innerText||'',
    firstHead:(document.querySelector('#list .day-head')||{}).innerText||'',
    ids:ev.map(function(e){return e.id;}),
    churches:${JSON.stringify(CHURCHES)}.filter(function(i){return ev.some(function(e){return e.id===i;});}).length,
    stalin:ev.some(function(e){return e.id==='${STALIN}';}),
    dm:dm, cities:document.getElementById('cities-data').textContent};
})()`);
check("P53 live raw 702 / 去重卡 700 / hero 700,700,38", base.ev === 702 && base.cards === 700 && JSON.stringify(base.hs) === JSON.stringify(["700","700","38"]), JSON.stringify({ ev: base.ev, cards: base.cards, hs: base.hs }));
check("P53 live 首日 12月25日 120 个活动 / 多日 77 个", /12月25日/.test(base.firstHead) && /120/.test(base.firstHead) && base.dm.some(x => /77/.test(x)), base.firstHead + " | " + base.dm.join(","));
check("P53 live 新 10 条（含 7 教堂 + Сталин）均在数据中", base.churches === 9 && base.stalin && P53.every(i => base.ids.includes(i)), JSON.stringify({ churches: base.churches, stalin: base.stalin }));
check("P53 live 过期/重复/既有审核项不出现", !base.ids.some(i => /^(5ed752a3|18f283|f9e505a2)/.test(i)));
check("P53 live Слуцк 城市可用", /Слуцк/.test(base.cities));
await c.shot(`${OUT}/p53_live_home_1280.png`);

const sr = await search("Рождественские");
check("P53 live 搜索 Рождественские → 13 条，含 9 个教堂", sr.n === 13 && CHURCHES.every(i => sr.ids.includes(i)), JSON.stringify({ n: sr.n, ids: sr.ids.slice(0, 5) }));
check("P53 live 教堂标题本地化（自由广场总主教座堂…）", sr.titles.some(t => /自由广场总主教座堂的圣诞礼拜/.test(t)) && sr.titles.some(t => /天主教堂的圣诞弥撒/.test(t)), sr.titles.slice(0, 3).join(" | "));
await c.shot(`${OUT}/p53_live_search_church_1280.png`);

const st = await search("Сталина");
const stCard = await c.ev(`(function(){var c=document.querySelector('#list .card[data-id="${STALIN}"]'); return c?c.innerText.replace(/\\s+/g,' ').trim():'';})()`);
check("P53 live 搜索 Сталина → 1 条官邸活动", st.n === 1 && st.ids[0] === STALIN, JSON.stringify({ n: st.n, id: st.ids[0] }));
check("P53 live 官邸卡片：严寒老人官邸 / 10:00–17:00 / 15–25 BYN / 洛沙内", /严寒老人官邸/.test(stCard) && /10:00–17:00/.test(stCard) && /15–25 BYN/.test(stCard) && /Лошаны/.test(stCard), stCard.slice(0, 280));
await c.ev(`(function(){var a=document.querySelector('#list .card[data-id="${STALIN}"] .card-title'); if(a) a.click(); return true;})()`);
await sleep(600);
let m = await c.ev(`(function(){var o=document.getElementById('evOverlay'); if(!o||o.hidden) return {open:false}; var m=o.querySelector('.ev-modal')||o; return {open:true, title:(document.getElementById('evTitle')||{}).innerText||'', text:m.innerText.replace(/\\s+/g,' ').trim()};})()`);
check("P53 live 官邸弹窗：标题 + Т-50 / 11:00 / 15–25 BYN", m.open && /严寒老人官邸/.test(m.title) && /[ТT]-50/.test(m.text) && /11:00/.test(m.text) && /15–25 BYN/.test(m.text) && /с 25 декабря по 3 января/i.test(m.text), m.title + " || " + m.text.slice(0, 160));
await c.shot(`${OUT}/p53_live_modal_stalin_1280.png`);
await c.ev(`(function(){var ov=document.getElementById('evOverlay'); if(ov&&!ov.hidden){var b=ov.querySelector('.ev-close'); if(b)b.click();} return true;})()`);
await sleep(350);

await search("Рождественские");
await c.ev(`(function(){var a=document.querySelector('#list .card[data-id="${CHURCH}"] .card-title'); if(a) a.click(); return true;})()`);
await sleep(600);
m = await c.ev(`(function(){var o=document.getElementById('evOverlay'); if(!o||o.hidden) return {open:false}; var m=o.querySelector('.ev-modal')||o; return {open:true, title:(document.getElementById('evTitle')||{}).innerText||'', text:m.innerText.replace(/\\s+/g,' ').trim()};})()`);
check("P53 live 教堂弹窗：自由广场总主教座堂 / 10:00–18:30 / 11:30 / 15:15 / 18:30 / 21:45 / площадь Свободы, 9",
  m.open && /自由广场总主教座堂的圣诞礼拜/.test(m.title) && /10:00–18:30/.test(m.text) && /11:30/.test(m.text) && /15:15/.test(m.text) && /18:30/.test(m.text) && /21:45/.test(m.text) && /площадь Свободы, 9/.test(m.text), m.title + " || " + m.text.slice(0, 200));
await c.shot(`${OUT}/p53_live_modal_church_1280.png`);

// German deep link (localized title comes from published translation cache)
const deTitle = (LT[STALIN] && LT[STALIN].tl && LT[STALIN].tl.de) || "";
await c.nav(`${BASE}?lang=de&event=${STALIN}&nostats=1&p53=${Date.now()}`);
await c.waitReady(); await sleep(700);
const de = await c.ev(`(function(){var o=document.getElementById('evOverlay');return {lang:document.documentElement.lang, open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:(o||{}).innerText||''};})()`);
check("P53 live DE 官邸弹窗：标题为本语言且含 Stalin-Linie", de.lang === "de" && de.open && deTitle && norm(de.title) === norm(deTitle) && /Stalin-Linie/.test(de.title) && !/[А-Яа-я]/.test(de.title), de.title + " (expected " + deTitle + ")");
await c.shot(`${OUT}/p53_live_de_modal_1280.png`);

await c.viewport(390, 844, true); await c.media("light");
await c.nav(`${BASE}?lang=zh&event=${STALIN}&nostats=1&p53=${Date.now()}`);
await c.waitReady(); await sleep(700);
const mob = await c.ev(`(function(){var o=document.getElementById('evOverlay');return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', docW:document.documentElement.scrollWidth, iw:innerWidth};})()`);
check("P53 live 390：官邸弹窗本地化且无横溢", mob.open && /严寒老人官邸/.test(mob.title) && mob.docW <= mob.iw + 1, JSON.stringify(mob));
await c.shot(`${OUT}/p53_live_modal_390.png`);

await c.nav(`${BASE}?lang=zh&nostats=1&p53=${Date.now()}`);
await c.waitReady(); await sleep(700);
const mobHome = await c.ev(`(function(){return {cards:document.querySelectorAll('#list .card').length, iw:innerWidth, docW:document.documentElement.scrollWidth};})()`);
check("P53 live 390 首页 700 卡且无横溢", mobHome.cards === 700 && mobHome.docW <= mobHome.iw + 1, JSON.stringify(mobHome));
await c.shot(`${OUT}/p53_live_home_390.png`);

check("P53 live 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
console.log(`P53 LIVE: ${pass}/${pass + fail} pass` + (fails.length ? `, fails: ${fails.join(" | ")}` : ""));
process.exit(fail ? 1 : 0);
