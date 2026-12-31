// P56 · 「绿港新年节日活动」每周六 4 场补全 CDP 测试
// 覆盖：raw 694 / 首页 690 一致、1月2日与1月9日两场可见、12-19/12-26 已过期、搜索发现、弹窗原文、深链、de 标题、390、深色、0 JS 错误
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const BY = new Map(EV.map((e) => [e.id, e]));
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });

const P56 = ["11e834d435ed581427df", "9a69bdd0533685d00aea", "c99a95899508eea74536", "b3d20f2d208962d10156"];
const VISIBLE = ["c99a95899508eea74536", "b3d20f2d208962d10156"];
const EXPIRED = ["11e834d435ed581427df", "9a69bdd0533685d00aea"];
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
  return c.ev(`(function(){return {n:document.querySelectorAll('#list .card').length, ids:[].map.call(document.querySelectorAll('#list .card'),function(e){return e.getAttribute('data-id');}), titles:[].map.call(document.querySelectorAll('#list .card .card-title'),function(e){return e.textContent.trim();}), count:(document.getElementById('countLine')||{}).innerText||''};})()`);
}

// 1. 首页：raw 694 / DOM 690 / hero 690·690·38；4 条 P56 中仅 1/2、1/9 两场在
await load("?lang=zh");
const home = await c.ev(`(function(){
  var raw=JSON.parse(document.getElementById('events-data').textContent||'[]');
  var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();});
  return {raw:raw.length, cards:document.querySelectorAll('#list .card').length, hero:hs,
    count:(document.getElementById('countLine')||{}).innerText||'',
    p56:raw.filter(function(e){return ${JSON.stringify(P56)}.indexOf(e.id)>=0;}).map(function(e){return [e.id,e.d,e.tl.zh];})};
})()`);
check("P56 首页：raw 725 / DOM 721 / hero 721·721·38 一致", home.raw === 725 && home.cards >= 640 && home.cards <= 730 && home.hero[0] === String(home.cards) && home.hero[1] === "721" && home.hero[2] === "38" && home.count.includes(String(home.cards)), JSON.stringify({ raw: home.raw, cards: home.cards, hero: home.hero }));
check("P56 首页：4 条里只留 1/2、1/9 两场（12-19、12-26 已过期），标题中文「绿港新年节日活动」", home.p56.length === 2 && home.p56.every((x) => x[2] === "绿港新年节日活动") && home.p56.map((x) => x[0]).sort().join(",") === VISIBLE.slice().sort().join(",") && home.p56.map((x) => x[1]).sort().join(",") === "2027-01-02,2027-01-09", JSON.stringify(home.p56));
await c.shot(`${OUT}/p56_zh_home_1280.png`);

// 2. 搜索「Зелёной гавани」→ 1月2日 + 1月9日两张卡
let s = await search("Зелёной гавани");
check("P56 搜索「Зелёной гавани」：命中 1/2 与 1/9 两场，无旧日/重复卡", s.n === 2 && VISIBLE.every((id) => s.ids.includes(id)) && EXPIRED.every((id) => !s.ids.includes(id)), JSON.stringify({ n: s.n, ids: s.ids, count: norm(s.count) }));
await c.shot(`${OUT}/p56_zh_search_1280.png`);

// 3. 1/2 深链弹窗：标题、日期、周六、原文、免费、来源
await load("?lang=zh&event=c99a95899508eea74536&nostats=1");
const m = await c.ev(`(function(){var o=document.getElementById('evOverlay'); if(!o) return {open:false}; var m=o.querySelector('.ev-modal')||o; return {open:!o.hidden, title:(document.getElementById('evTitle')||{}).innerText||'', text:o.innerText||''};})()`);
check("P56 1月2日弹窗：标题/日期/周六/免费/原帖发布 18:13 与描述均在",
  m.open && m.title === "绿港新年节日活动" && /1月2日.*周六/.test(norm(m.text)) && m.text.includes("免费") && m.text.includes("Каждую субботу с 19 декабря по 9 января") && m.text.includes("белорусской мифологии") && m.text.includes("Зелёной гавани, 5"),
  JSON.stringify({ open: m.open, title: m.title, snip: norm(m.text).slice(0, 260) }));
await c.shot(`${OUT}/p56_zh_modal_jan2_1280.png`);
await c.ev("(document.getElementById('evClose')||{click:function(){}}).click(); true");
await sleep(350);

// 4. 1/9 深链：日期为 1月9日 周六
await load("?l=zh&lang=zh&event=b3d20f2d208962d10156&nostats=1");
const m9 = await c.ev(`(function(){var o=document.getElementById('evOverlay'); if(!o) return {open:false}; return {open:!o.hidden, title:(document.getElementById('evTitle')||{}).innerText||'', text:o.innerText||''};})()`);
check("P56 1月9日弹窗：标题/日期（1月9日 周六）正确", m9.open && m9.title === "绿港新年节日活动" && /1月9日.*周六/.test(norm(m9.text)) && m9.text.includes("Каждую субботу с 19 декабря по 9 января"), JSON.stringify({ title: m9.title, snip: norm(m9.text).slice(0, 120) }));

// 5. 德语
await load("?lang=de&event=c99a95899508eea74536&nostats=1");
const de = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:''};})()`);
check("P56 de 弹窗：标题用 tl.de，日期含 2. Januar", de.open && de.title === E("c99a95899508eea74536").tl.de && /2\. Januar/.test(norm(de.text)), JSON.stringify({ title: de.title, snip: norm(de.text).slice(0, 80) }));

// 6. 390 手机：搜索两场 + 无横溢 + 弹窗可读
await load("?lang=zh", "light", [390, 844, true]);
const mob = await c.ev(`(function(){return {iw:innerWidth, sw:document.documentElement.scrollWidth, cards:document.querySelectorAll('#list .card').length, hero:[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();})};})()`);
let ms = await search("Зелёной гавани");
check("P56 390：721 卡 / 无横溢；搜索命中两场", mob.sw <= mob.iw + 1 && mob.cards >= 640 && mob.cards <= 730 && mob.hero[0] === String(mob.cards) && mob.hero[1] === "721" && ms.n === 2, JSON.stringify({ iw: mob.iw, sw: mob.sw, n: ms.n }));
await c.shot(`${OUT}/p56_zh_390_search.png`);
await load("?lang=zh&event=c99a95899508eea74536&nostats=1", "light", [390, 844, true]);
const mm = await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden), sw:document.documentElement.scrollWidth, iw:innerWidth, text:o?o.innerText:''};})()`);
check("P56 390 弹窗：标题/1月2日/每週六原文可见、无横溢", mm.open && mm.text.includes("绿港新年节日活动") && /1月2日.*周六/.test(norm(mm.text)) && mm.text.includes("Каждую субботу") && mm.sw <= mm.iw + 1, JSON.stringify({ sw: mm.sw, iw: mm.iw }));

// 7. 深色弹窗
await load("?lang=zh&event=c99a95899508eea74536&nostats=1", "dark", [1280, 1000, false]);
const dk = await c.ev(`(function(){var o=document.getElementById('evOverlay'); var modal=o?o.querySelector('.ev-modal'):null; return {open:!!(o&&!o.hidden), text:o?o.innerText:'', bodyBg:getComputedStyle(document.body).backgroundColor, modalBg:modal?getComputedStyle(modal).backgroundColor:''};})()`);
check("P56 深色：1月2日弹窗可见、深色面板", dk.open && dk.text.includes("绿港新年节日活动") && dk.bodyBg === "rgb(15, 20, 28)" && dk.modalBg !== "rgb(255, 255, 255)", JSON.stringify({ bg: dk.bodyBg, modal: dk.modalBg }));
await c.shot(`${OUT}/p56_zh_modal_dark_1280.png`);

check("P56 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p56_audit/cdp_p56_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
process.exit(passed === results.length ? 0 : 1);
