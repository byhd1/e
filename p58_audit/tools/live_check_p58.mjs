// P58 线上验证：布列斯特 12-27~30 三类活动；684 raw / 682 卡 / hero 682·682·38；旧自动条被替换；搜索/弹窗/语言/无横溢。
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots_live";
fs.mkdirSync(OUT, { recursive: true });
const BASE = "https://byhd1.github.io/e/";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const BY = new Map(EV.map((e) => [e.id, e]));
const P58 = ["993e1b49ed410763afad", "d264369cbf378d7a7806", "510dd0675495385f1e52", "0ea3d7ebe59afbfbdc56",
  "e2918938144522b19647", "c5865a13a1f68495733e", "03fdbc177f37a31da5dd", "48c8b925cc8cfbc561f1",
  "d1d166dc476ae8ef2975", "a86c0a2cbe940ee40e8d", "345751cd49b26909a5ef", "f077d24a73eed8a79ac2"];
const FAIR = "d264369cbf378d7a7806";   // 12-28 集市
const LENIN = "a86c0a2cbe940ee40e8d";  // 12-28 列宁广场
const OLD = "3c84d092b3d50649da81";
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
const c = await connect();
let pass = 0, fail = 0;
const fails = [];
function check(name, ok, info = "") {
  if (ok) { pass++; console.log("PASS", name, info); }
  else { fail++; fails.push(name); console.log("FAIL", name, info); }
}
async function go(q, vp = [390, 844, true], media = "light") {
  await c.viewport(vp[0], vp[1], vp[2]);
  await c.media(media);
  await c.nav(BASE + q + (q.includes("?") ? "&" : "?") + "_=" + Date.now());
  await c.waitReady(); await sleep(700);
}
const homeState = () => c.ev(`(function(){
  var raw=JSON.parse(document.getElementById('events-data').textContent||'[]');
  var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();});
  return {raw:raw.length, cards:document.querySelectorAll('#list .card').length, hero:hs,
    old:raw.some(function(e){return e.id===${JSON.stringify(OLD)};}),
    p58:raw.filter(function(e){return ${JSON.stringify(P58)}.indexOf(e.id)>=0;}).length,
    sw:document.documentElement.scrollWidth, iw:innerWidth};
})()`);
const modalState = () => c.ev(`(function(){var o=document.getElementById('evOverlay'); var m=o?o.querySelector('.ev-modal'):null; return {open:!!(o&&!o.hidden), title:(document.getElementById('evTitle')||{}).innerText||'', text:o?o.innerText:'', sw:document.documentElement.scrollWidth, iw:innerWidth, bg:m?getComputedStyle(m).backgroundColor:''};})()`);
async function search(term) {
  await c.ev(`(function(){var q=document.getElementById('q'); q.value=${JSON.stringify(term)}; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(700);
  return c.ev(`(function(){return {n:document.querySelectorAll('#list .card').length, ids:[].map.call(document.querySelectorAll('#list .card'),function(e){return e.getAttribute('data-id');}), count:(document.getElementById('countLine')||{}).innerText||''};})()`);
}

// 1) 390 首页
await go("?lang=zh&nostats=1");
const h = await homeState();
check("P58 LIVE 390 首页：raw 684 / 682 卡 / hero 682·682·38 / 无横溢 / 旧自动条 absent",
  h.raw === 684 && h.cards === 682 && h.hero[0] === "682" && h.hero[1] === "682" && h.hero[2] === "38" && h.sw <= h.iw + 1 && !h.old && h.p58 === 12, JSON.stringify(h));
await c.shot(`${OUT}/p58_live_390_home.png`);

// 2) 搜索 город мастеров
const s = await search("Город мастеров");
check("P58 LIVE 390 搜索「Город мастеров」：P58 四条全部命中", P58.slice(4, 8).every((id) => s.ids.includes(id)) && s.n >= 4, JSON.stringify({ n: s.n, ids: s.ids.slice(0, 12) }));
await c.shot(`${OUT}/p58_live_390_search.png`);

// 3) 12-27 集市弹窗
await go(`?lang=zh&event=993e1b49ed410763afad&nostats=1`);
const m1 = await modalState();
check("P58 LIVE 390 集市弹窗：标题/12月27日/11:00–20:00/原文/地址/无横溢",
  m1.open && m1.title === BY.get("993e1b49ed410763afad").tl.zh && /12月27日.*周日.*11:00–20:00/.test(norm(m1.text)) &&
  m1.text.includes("торговые ряды от Советской до Куйбышева") && m1.text.includes("улица Гоголя") && m1.sw <= m1.iw + 1,
  JSON.stringify({ open: m1.open, title: m1.title, sw: m1.sw, iw: m1.iw, snip: norm(m1.text).slice(0, 240) }));
await c.shot(`${OUT}/p58_live_390_modal.png`);

// 4) 12-28 列宁广场弹窗
await go(`?lang=zh&event=${LENIN}&nostats=1`);
const m2 = await modalState();
check("P58 LIVE 390 列宁广场弹窗：标题/12月28日/时间待定/площадь Ленина/无横溢",
  m2.open && m2.title === BY.get(LENIN).tl.zh && /12月28日.*周一/.test(norm(m2.text)) && m2.text.includes("时间待定") && m2.text.includes("площадь Ленина") && m2.sw <= m2.iw + 1,
  JSON.stringify({ open: m2.open, title: m2.title, snip: norm(m2.text).slice(0, 220) }));
await c.shot(`${OUT}/p58_live_390_modal_lenin.png`);

// 5) 德语集市弹窗
await go(`?lang=de&event=${FAIR}&nostats=1`, [390, 844, true], "light");
const d = await modalState();
check("P58 LIVE de 弹窗：tl.de 标题 / 28. Dezember / 原文保留",
  d.open && d.title === BY.get(FAIR).tl.de && /28\. Dezember/.test(norm(d.text)) && d.text.includes("торговые ряды"), JSON.stringify({ title: d.title, snip: norm(d.text).slice(0, 140) }));
await c.shot(`${OUT}/p58_live_de_modal.png`);

// 6) 1280 桌面
await go("?lang=zh&nostats=1", [1280, 1000, false], "light");
const hd = await homeState();
check("P58 LIVE 1280 首页：raw 684 / 682 卡 / hero 682·682·38 / 无横溢",
  hd.raw === 684 && hd.cards === 682 && hd.hero[0] === "682" && hd.hero[1] === "682" && hd.hero[2] === "38" && hd.sw <= hd.iw + 1, JSON.stringify(hd));
await c.shot(`${OUT}/p58_live_1280_home.png`);
const sd = await search("Гоголя");
check("P58 LIVE 1280 搜索「Гоголя」：P58 前 8 条（12-27~30）都在且结果>=8",
  P58.slice(0, 8).every((id) => sd.ids.includes(id)) && sd.n >= 8, JSON.stringify({ n: sd.n }));
await c.shot(`${OUT}/p58_live_1280_search.png`);

const errs = (c.errs || []).filter((e) => !/favicon|ERR_ABORTED/i.test(e));
check("P58 LIVE 全程无 JS 运行时错误", errs.length === 0, JSON.stringify(errs.slice(0, 4)));
console.log(`P58 LIVE: ${pass}/${pass + fail} pass`);
fs.writeFileSync("p58_audit/live_check_p58_summary.json", JSON.stringify({ when: new Date().toISOString(), pass, fail, fails }, null, 2));
process.exit(fail ? 1 : 0);
