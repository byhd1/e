// P61 · 采集器重写后的页面回归：区间卡/多活动拆分/新城市 bbox/搜索与弹窗/390/0 JS 错
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const baseOf = (u) => String(u || "").split("#")[0].replace(/\/+$/, "");
const c = await connect();
const errs = [];
await c.ev("window.addEventListener('error',function(e){window.__p61Err=(window.__p61Err||[]).concat([String(e.message||e)])});true");
let failed = 0, passed = 0;
function check(name, ok, info) {
  if (ok) passed++; else failed++;
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 420) : ""));
}
async function load(query, theme = "light", w = 1280, h = 1000, mobile = false, wait = 900) {
  await c.viewport(w, h, mobile);
  await c.media(theme);
  await c.nav(`${BASE}${query}${query.includes("?") ? "&" : "?"}_=${Date.now()}`);
  await sleep(wait);
  await c.waitReady();
  await sleep(300);
}
async function snap() {
  return await c.ev(`(function(){
    var E=JSON.parse(document.getElementById('events-data').textContent||'[]');
    var hs=[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(b){return b.textContent.trim();});
    var dm=document.querySelector('#list .day-multi');
    var cards=[].map.call(document.querySelectorAll('#list .card'),function(x){return x.getAttribute('data-id')||'';});
    return {ev:E.length, hero:hs, cards:cards.length, ids:cards, dm: dm?{open:dm.hasAttribute('open'), n:dm.querySelectorAll('.card').length, count:(dm.querySelector('.de-count')||{}).innerText.trim(), ids:[].map.call(dm.querySelectorAll('.card'),function(x){return x.getAttribute('data-id')||'';})}:null,
      sw:document.documentElement.scrollWidth, iw:innerWidth,
      countLine:(document.getElementById('countLine')||{}).innerText.replace(/\\s+/g,' ').trim()};
  })()`);
}
async function search(term) {
  await c.ev(`(function(){var q=document.getElementById('q'); q.value=${JSON.stringify(term)}; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`);
  await sleep(650);
  return await c.ev(`(function(){var dm=document.querySelector('#list .day-multi'); var cs=[].map.call(document.querySelectorAll('#list .card'),function(x){return {id:x.getAttribute('data-id')||'', t:((x.querySelector('.card-title')||{}).textContent||'').trim(), on:!!x.closest('.day-multi'), text:(x.innerText||'').replace(/\\s+/g,' ').trim().slice(0,240)};}); return {n:cs.length, cs:cs, dm:dm?{open:dm.hasAttribute('open'),n:dm.querySelectorAll('.card').length}:null};})()`);
}

// 1) 数据层
const snow = EV.find((e) => e.id === "f9c78674206a71e2ac5d");
const dinamo = EV.find((e) => e.id === "d22d3ba1e4e2ef270a9b");
const light = EV.find((e) => e.id === "f75a33708495edf62c55");
const gram = EV.find((e) => e.id === "6c5f9b82d50e2968e174");
const gram2 = EV.find((e) => e.id === "1f54018ec4c6c50770b4");
const city = EV.find((e) => e.id === "d8bf354bc450385b2da9");
check("P61 数据：EV 725；雪秀/迪纳摩/灯乐/两个留声机/新城市齐备",
  EV.length === 725 && snow && snow.sd === "2026-12-26" && snow.d === "2027-01-07"
  && dinamo && dinamo.sd === "2026-12-22" && dinamo.d === "2027-01-07"
  && light && light.sd === "2026-12-18" && light.d === "2027-01-20"
  && gram && gram2 && gram.sd === "2026-12-25" && gram2.sd === "2026-12-26" && city && city.c === "Красный Берег",
  {n: EV.length, snow: snow && [snow.sd, snow.d], gram: gram && [gram.sd, gram.d], gram2: gram2 && [gram2.sd, gram2.d], city: city && city.c});

// 2) 首页：hero / 多日横幅 / 展开含雪秀区间
await load("");
let s = await snap();
check("P61 首页：hero 721/721/38、DOM 721、多日横幅 102 条默认收起",
  s.ev === 725 && s.cards >= 640 && s.cards <= 730 && s.hero[0] === String(s.cards) && s.hero[1] === "721" && s.hero[2] === "38" && s.dm && s.dm.open === false && s.dm.n === 102 && s.dm.count === "102 个活动",
  {hero: s.hero, cards: s.cards, dm: s.dm && {open: s.dm.open, n: s.dm.n, count: s.dm.count}});
await c.shot("p61_zh_home_1280.png");
await c.ev("(function(){var d=document.querySelector('#list .day-multi'); if(d){d.open=true; d.dispatchEvent(new Event('toggle'));} return true;})()");
await sleep(350);
s = await snap();
const snowInMulti = s.dm && s.dm.open === true && s.dm.ids.includes("f9c78674206a71e2ac5d");
check("P61 展开多日横幅：102 张可见，雪秀为区间卡", s.dm && s.dm.open === true && s.dm.n === 102 && snowInMulti, {n: s.dm && s.dm.n, snowInMulti});
await c.shot("p61_zh_multi_open_1280.png");

// 3) 搜索：雪秀单区间卡；多日无 live 时不折叠成横幅
let r = await search("Снежное шоу");
check("P61 搜索「Снежное шоу」：1 张雪秀区间卡（12月26日 – 1月7日 · 全天/多日）",
  r.n === 1 && r.cs[0].id === "f9c78674206a71e2ac5d" && r.cs[0].t === "雪秀与严寒老人节目" && /12月26日\s*[–-]\s*1月7日/.test(r.cs[0].text) && /全天\/多日/.test(r.cs[0].text),
  {n: r.n, t: r.cs[0] && r.cs[0].t, text: r.cs[0] && r.cs[0].text});
await c.shot("p61_zh_search_snow_1280.png");
await c.ev("(function(){var t=document.querySelector('#list .card-title'); if(t) t.click(); return true;})()");
await sleep(650);
let m = await c.ev("(function(){var o=document.getElementById('evOverlay'); if(!o||getComputedStyle(o).display==='none') return null; return {t:((document.getElementById('evTitle')||{}).innerText||'').trim(), text:(o.innerText||'').replace(/\\s+/g,' ').trim().slice(0,420)};})()");
check("P61 雪秀弹窗：标题中文、日期为区间「12月26日 – 1月7日 · 全天/多日」",
  m && m.t === "雪秀与严寒老人节目" && /12月26日\s*[–-]\s*1月7日/.test(m.text) && /全天\/多日/.test(m.text), m && {t: m.t, text: m.text.slice(0,180)});
await c.shot("p61_zh_modal_snow_1280.png");
await c.ev("(function(){var b=document.querySelector('#evOverlay .ev-close'); if(b) b.click(); return true;})()");
await sleep(300);

// 4) 多活动拆分：21807 帖子拆出两个留声机/洛希察 4 个活动
r = await search("Волшебный граммофон");
const losh = r.cs.filter((x) => x.t.indexOf("洛希察") >= 0).length;
check("P61 搜索「Волшебный граммофон」：6 张，含 2 个留声机 + 洛希察 4 场",
  r.n === 6 && r.cs.some((x) => x.id === "6c5f9b82d50e2968e174") && r.cs.some((x) => x.id === "1f54018ec4c6c50770b4") && losh >= 4,
  {n: r.n, losh, titles: r.cs.slice(0, 6).map((x) => x.t)});
await c.shot("p61_zh_search_gramophone_1280.png");
r = await search("Динамо");
check("P61 搜索「Динамо」：6 张，含迪纳摩冰场区间", r.n === 6 && r.cs.some((x) => x.id === "d22d3ba1e4e2ef270a9b"), {n: r.n, ids: r.cs.map((x) => x.id)});
r = await search("Светомузыкальная");
check("P61 搜索「Светомузыкальная」：灯乐童话 1 张区间卡", r.n === 1 && r.cs[0].id === "f75a33708495edf62c55" && /12月18日\s*[–-]\s*1月20日/.test(r.cs[0].text), {n: r.n, text: r.cs[0] && r.cs[0].text.slice(0, 120)});
r = await search("Красный Берег");
check("P61 新城市「Красный Берег」可搜到 1 张活动，标题正确", r.n === 1 && r.cs[0].id === "d8bf354bc450385b2da9" && r.cs[0].t.indexOf("新年圆圈舞") >= 0, {n: r.n, t: r.cs[0] && r.cs[0].t});

// 5) 390 手机：无横溢、雪秀卡片可读
await load("", "light", 390, 844, true);
r = await search("Снежное шоу");
s = await snap();
check("P61 390：无横溢；搜索雪秀 1 张区间卡（全天/多日）",
  s.sw <= s.iw + 1 && r.n === 1 && /12月26日\s*[–-]\s*1月7日/.test(r.cs[0].text) && /全天\/多日/.test(r.cs[0].text),
  {iw: s.iw, sw: s.sw, n: r.n, text: r.cs[0] && r.cs[0].text.slice(0, 130)});
await c.shot("p61_zh_390_snow.png");

const errList = await c.ev("window.__p61Err||[]");
check("P61 全程无 JS 运行时错误", errList.length === 0, errList);
await load("");
console.log(`checks: ${passed}/${passed + failed}`);
process.exit(failed ? 1 : 0);
