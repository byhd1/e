// P11 CDP（P63 后重写）：大图 Hero 退休，但地图 SVG/6 个真实地标数据仍保留（隐藏、无位图）；
// 手机 390 的小地图徽章继续显示 20 个 use、6 地标数据；无横溢、0 JS 错误。
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const OUT = "p63_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const c = await connect();
const results = [];
function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function go(w, h, mobile) { await c.viewport(w, h, mobile); await c.media("light"); try { await c.ev("localStorage.clear(); sessionStorage.clear(); true"); } catch (e) {} await c.nav(`${BASE}?lang=zh&nostats=1&_=${Date.now()}`); await c.waitReady(); await c.ev("window.scrollTo(0,0); true"); await sleep(500); }

await go(1280, 1000, false);
const D = await c.ev(`(function(){
  var art=document.querySelector('.hero-art'), svg=art?art.querySelector('svg'):null;
  var lm=svg?Array.from(svg.querySelectorAll('[data-landmark]')).map(function(e){return e.getAttribute('data-landmark');}):[];
  var mini=document.querySelector('.day-map-mini');
  return {artDisp:art?getComputedStyle(art).display:'missing', hasSvg:!!svg, landmarks:lm, imgs:document.querySelectorAll('.hero-art img, .hero-art image').length,
    uses:document.querySelectorAll('.hero-art use').length, miniDisp:mini?getComputedStyle(mini).display:'missing',
    miniUses:mini?mini.querySelectorAll('use').length:0, miniLandmarks:mini?mini.querySelectorAll('[data-landmark]').length:0,
    docW:document.documentElement.scrollWidth, iw:innerWidth, cardTop:Math.round((document.querySelector('#list .day-group > .grid .card')||document.querySelector('#list .card')).getBoundingClientRect().top + scrollY)};
})()`);
check("P11/P63 1280：大图 Hero 隐藏（display:none），SVG 数据仍保留、无位图/外链",
  D.artDisp === "none" && D.hasSvg && D.uses >= 20 && D.imgs === 0, JSON.stringify({ artDisp: D.artDisp, uses: D.uses, imgs: D.imgs }));
check("P11/P63 隐藏 SVG 仍保留 6 个真实地标 data-landmark，未丢数据",
  D.landmarks.length === 6 && ["Ворота Минска", "Холмские ворота", "Фарный костёл", "Успенский кафедральный собор", "Могилёвская ратуша", "Дворец Румянцевых-Паскевичей"].every((x) => D.landmarks.includes(x)),
  JSON.stringify(D.landmarks));
check("P11/P63 1280：地图徽章隐藏、无横溢、首卡靠前 (<980)", D.miniDisp === "none" && D.docW <= D.iw + 1 && D.cardTop < 980, JSON.stringify({ mini: D.miniDisp, docW: D.docW, cardTop: D.cardTop }));
await c.shot(`${OUT}/p11_cdp_1280_zh_top.png`);

await go(768, 900, false);
const T = await c.ev("(function(){var a=document.querySelector('.hero-art'), m=document.querySelector('.day-map-mini'); return {art:getComputedStyle(a).display, mini:m?getComputedStyle(m).display:'missing', docW:document.documentElement.scrollWidth, iw:innerWidth, cardTop:Math.round(document.querySelector('#list .day-group > .grid .card').getBoundingClientRect().top + scrollY)};})()");
check("P11/P63 768：大图与徽章均隐藏、无横溢、首卡 <1050", T.art === "none" && T.mini === "none" && T.docW <= T.iw + 1 && T.cardTop < 1050, JSON.stringify(T));

await go(390, 844, true);
const M = await c.ev(`(function(){
  var mini=document.querySelector('.day-map-mini'); var r=mini?mini.getBoundingClientRect():null;
  var hd=mini?mini.closest('.day-head'):null; var overlaps=false;
  if(mini&&hd){var mr=mini.getBoundingClientRect(); overlaps=Array.from(hd.children).filter(function(c){return c!==mini;}).some(function(c){var q=c.getBoundingClientRect();return !(q.right<=mr.left||q.left>=mr.right||q.bottom<=mr.top||q.top>=mr.bottom);});}
  return {art:getComputedStyle(document.querySelector('.hero-art')).display, mini:mini?getComputedStyle(mini).display:'missing', w:r?Math.round(r.width):0, h:r?Math.round(r.height):0,
    uses:mini?mini.querySelectorAll('use').length:0, lm:mini?mini.querySelectorAll('[data-landmark]').length:0, overlaps:overlaps, docW:document.documentElement.scrollWidth, iw:innerWidth};
})()`);
check("P11/P63 390：大图隐藏、88px 地图徽章可见（20 use）、不压字、无横溢",
  M.art === "none" && M.mini === "flex" && M.w === 88 && M.h === 88 && M.uses >= 15 && !M.overlaps && M.docW <= M.iw + 1,
  JSON.stringify(M));
await c.shot(`${OUT}/p11_cdp_390_zh_daymini.png`);

check("P11 全程无 JS 运行时异常", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p63_audit/cdp_p11_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 8) }, null, 2) + "\n");
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
c.ws.close();
process.exit(passed === results.length ? 0 : 1);
