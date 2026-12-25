// P54 · 采集器重构后的公开站回归（724 raw / 722 cards / 722 hero）
// 覆盖：LLM 放行的旧误杀活动可见、人工拒绝/失败案例不在池中、搜索、弹窗、390、深色、0 JS 错
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const BY = new Map(EV.map((e) => [e.id, e]));
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });

const RESTORED = [
  "e5ce26b9b778c5ba8dc8", "da08cc432713e414bc4f", "2737551b230a166b8b2d",
  "2f0235cc5cfbacee2aba", "bccf67c85f270f3489ce", "aa88d8bc4761ac72e9ae",
  "8776487dab3aa95615eb", "9c327aef0e275c0424f0", "08a99c94391824813b9b",
  "e1a828d08da2fd002ee7", "80f4d84acb429c95dcf2", "745b61697464a1bdbf29",
  "9b079e3b26608094b06b", "d0d6bf29031d46e44ab8",
];
const BOBR = "2f0235cc5cfbacee2aba";
const BAD = ["lida_vesti/20952", "lida_vesti/21010", "f9e505", "18f283", "5ed752", "brest_gl/18029"];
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

await load("?lang=zh");
const home = await c.ev(`(function(){
  var ev=JSON.parse(document.getElementById('events-data').textContent||'[]');
  var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();});
  var ids=${JSON.stringify(RESTORED)};
  var by={}; ev.forEach(function(e){by[e.id]=e;});
  var missing=ids.filter(function(i){return !by[i] || !document.querySelector('#list .card[data-id="'+i+'"]');});
  var bad=${JSON.stringify(BAD)}.filter(function(x){return ev.some(function(e){return (e.u||'').indexOf(x)>=0;});});
  return {raw:ev.length, cards:document.querySelectorAll('#list .card').length, hero:hs, missing:missing, bad:bad,
    count:(document.getElementById('countLine')||{}).innerText||'', firstHead:(document.querySelector('#list .day-head')||{}).innerText||'',
    mark:!!document.querySelector('#list .card[data-id="6b1cfd5f2ac35f69f352"]'), dom:document.getElementsByTagName('*').length};
})()`);
check("P54 首页：raw 724 / DOM 722 / hero 722·722·38", home.raw === 724 && home.cards === 722 && home.hero[0] === "722" && home.hero[1] === "722" && home.hero[2] === "38", JSON.stringify(home.hero));
check("P54 首页：15 个 LLM 放行事件 ID 全部在数据与卡片中；P51 教堂仍在；无被拒绝/失败项", home.missing.length === 0 && home.mark && home.bad.length === 0, JSON.stringify({ missing: home.missing, bad: home.bad }));
check("P54 首页：共 722 个活动；12月25日 130 个活动", home.count.includes("722") && home.firstHead.includes("12月25日") && home.firstHead.includes("130"), JSON.stringify({ count: home.count, head: home.firstHead.slice(0, 50) }));
await c.shot(`${OUT}/p54_zh_home_1280.png`);

let s = await search("Рождественские");
check("P54 搜索「Рождественские」：14 条结果（7 教堂+2 城+3 旧教堂+2 其它）", s.n === 14, JSON.stringify({ n: s.n, titles: s.titles.slice(0, 6) }));
await c.shot(`${OUT}/p54_zh_search_church_1280.png`);
const badS = await search("главной ёлки района");
check("P54 人工拒绝 Lida 20952 «главной ёлки района» 搜索为 0", badS.n === 0, JSON.stringify({ n: badS.n }));

// 旧规则误杀、LLM 放行的真实活动：打开 deep link
await load(`?lang=zh&event=${BOBR}&nostats=1`);
const m = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
const tt = BY.get(BOBR).tl.zh;
check("P54 LLM 放行活动弹窗：Бобруйск-Арена 新年滑冰（11:30 / 12月25日 / 标题 / 城市）", m.open && m.title === tt && m.text.includes("11:30") && m.text.includes("12月25日") && m.text.includes("Бобруйск"), JSON.stringify({ title: m.title, t: m.text.includes("11:30") }));
await c.shot(`${OUT}/p54_zh_modal_restored_1280.png`);

await load("?lang=zh", "light", [390, 844, true]);
const mob = await c.ev(`(function(){return {iw:innerWidth,sw:document.documentElement.scrollWidth,cards:document.querySelectorAll('#list .card').length,hero:[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();})};})()`);
let ms = await search("Рождественские");
check("P54 390：722 卡 / hero 722·722 / 无横溢；搜索 Рождественские 14 条", mob.sw <= mob.iw + 1 && mob.cards === 722 && mob.hero[0] === "722" && mob.hero[1] === "722" && ms.n === 14, JSON.stringify({ mob, n: ms.n }));
await c.shot(`${OUT}/p54_zh_390_search.png`);

await load("?lang=zh", "dark", [1280, 1000, false]);
const dk = await c.ev(`(function(){return {bg:getComputedStyle(document.body).backgroundColor, cards:document.querySelectorAll('#list .card').length};})()`);
check("P54 深色：body 深色、722 卡正常", dk.bg === "rgb(15, 20, 28)" && dk.cards === 722, JSON.stringify(dk));
await c.shot(`${OUT}/p54_zh_dark_1280.png`);

check("P54 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p54_audit/cdp_p54_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
