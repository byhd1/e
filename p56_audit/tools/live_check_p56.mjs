import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
import fs from "node:fs";
const OUT = "p12_audit/shots_live"; fs.mkdirSync(OUT, { recursive: true });
const BASE = "https://byhd1.github.io/e/";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf8"));
const BY = new Map(EV.map(e => [e.id, e]));
const VIS = ["c99a95899508eea74536", "b3d20f2d208962d10156"];
const EXP = ["11e834d435ed581427df", "9a69bdd0533685d00aea"];
const c = await connect(); let pass = 0, fail = 0; const fails = [];
const check = (n, ok, x = "") => { if (ok) { pass++; console.log("PASS", n, x); } else { fail++; fails.push(n); console.log("FAIL", n, x); } };
const norm = s => String(s || "").replace(/\s+/g, " ").trim();
async function go(q, vp = [1280, 1000, false], media = "light") {
  await c.viewport(vp[0], vp[1], vp[2]); await c.media(media);
  await c.nav(BASE + q + (q.includes("?") ? "&" : "?") + "_=" + Date.now()); await c.waitReady(); await sleep(850);
}
async function state() { return await c.ev(`(function(){var raw=JSON.parse(document.getElementById('events-data').textContent||'[]'); return {raw:raw.length,cards:document.querySelectorAll('#list .card').length,hero:[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.textContent.trim();}),count:(document.getElementById('countLine')||{}).innerText||'', p56:raw.filter(function(e){return ${JSON.stringify(VIS.concat(EXP))}.indexOf(e.id)>=0;}).map(function(e){return [e.id,e.d];}),iw:innerWidth,sw:document.documentElement.scrollWidth};})()`); }
async function search(term) { await c.ev(`(function(){var q=document.getElementById('q'); q.value=${JSON.stringify(term)}; q.dispatchEvent(new Event('input',{bubbles:true})); return true;})()`); await sleep(600); return await c.ev(`(function(){return {n:document.querySelectorAll('#list .card').length,ids:[].map.call(document.querySelectorAll('#list .card'),function(e){return e.getAttribute('data-id');})};})()`); }
async function modal(){ return await c.ev(`(function(){var o=document.getElementById('evOverlay'); return {open:!!(o&&!o.hidden),title:(document.getElementById('evTitle')||{}).innerText||'',text:o?o.innerText:'',sw:document.documentElement.scrollWidth,iw:innerWidth,bodyBg:getComputedStyle(document.body).backgroundColor};})()`); }

await go("?lang=zh&nostats=1");
const h = await state();
check("P56 LIVE 首页：raw 671 / DOM 669 / hero 669·669·38", h.raw === 671 && h.cards === 669 && h.hero.join(",") === "669,669,38" && h.count.includes("669"), JSON.stringify({raw:h.raw,cards:h.cards,hero:h.hero}));
check("P56 LIVE 4 条里只保留 1/2、1/9（12-19、12-26 过期）", h.p56.length === 2 && h.p56.map(x => x[0]).sort().join(",") === VIS.slice().sort().join(",") && h.p56.map(x => x[1]).sort().join(",") === "2027-01-02,2027-01-09", JSON.stringify(h.p56));
await c.shot(OUT + "/p56_live_home_1280.png");
const s = await search("Зелёной гавани");
check("P56 LIVE 搜索：命中 1/2、1/9 两场，无旧日/重复卡", s.n === 2 && VIS.every(id => s.ids.includes(id)) && EXP.every(id => !s.ids.includes(id)), JSON.stringify(s));
await c.shot(OUT + "/p56_live_search_1280.png");

await go("?lang=zh&event=c99a95899508eea74536&nostats=1");
let m = await modal();
check("P56 LIVE 1/2 弹窗：标题/1月2日周六/原文/免费/来源", m.open && m.title === "绿港新年节日活动" && /1月2日.*周六/.test(norm(m.text)) && m.text.includes("Каждую субботу с 19 декабря по 9 января") && m.text.includes("Зелёной гавани, 5") && m.text.includes("белорусской мифологии") && m.text.includes("免费"), JSON.stringify({title:m.title,snip:norm(m.text).slice(0,160)}));
await c.shot(OUT + "/p56_live_modal_jan2_1280.png");
await c.ev("try{document.getElementById('evClose').click();}catch(e){}; true"); await sleep(250);
await go("?lang=zh&event=b3d20f2d208962d10156&nostats=1");
m = await modal();
check("P56 LIVE 1/9 弹窗：标题/1月9日周六/原文", m.open && m.title === "绿港新年节日活动" && /1月9日.*周六/.test(norm(m.text)) && m.text.includes("Каждую субботу с 19 декабря по 9 января"), JSON.stringify({title:m.title,snip:norm(m.text).slice(0,100)}));

await go("?lang=de&event=c99a95899508eea74536&nostats=1");
const d = await modal();
check("P56 LIVE de 弹窗：tl.de 标题 + 2. Januar", d.open && d.title === BY.get("c99a95899508eea74536").tl.de && /2\. Januar/.test(norm(d.text)), JSON.stringify({title:d.title,snip:norm(d.text).slice(0,80)}));

await go("?lang=zh&nostats=1", [390, 844, true]);
const mo = await state(); const ms = await search("Зелёной гавани");
check("P56 LIVE 390：669 卡 / 无横溢 / 搜索两场", mo.cards === 669 && mo.sw <= mo.iw + 1 && ms.n === 2, JSON.stringify({cards:mo.cards,sw:mo.sw,iw:mo.iw,n:ms.n}));
await c.shot(OUT + "/p56_live_390_search.png");
await go("?lang=zh&event=c99a95899508eea74536&nostats=1", [390, 844, true]);
const mm = await modal();
check("P56 LIVE 390 弹窗：1/2 周六 + 原文 + 无横溢", mm.open && /1月2日.*周六/.test(norm(mm.text)) && mm.text.includes("Каждую субботу") && mm.sw <= mm.iw + 1, JSON.stringify({sw:mm.sw,iw:mm.iw}));
await c.shot(OUT + "/p56_live_390_modal.png");

await go("?lang=zh&event=c99a95899508eea74536&nostats=1", [1280, 1000, false], "dark");
const dk = await modal();
check("P56 LIVE 深色弹窗：可见 + 深色面板", dk.open && dk.text.includes("绿港新年节日活动") && dk.bodyBg === "rgb(15, 20, 28)", JSON.stringify({bg:dk.bodyBg,open:dk.open}));
await c.shot(OUT + "/p56_live_dark_1280.png");
check("P56 LIVE 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0,4)));
console.log("P56 LIVE: " + pass + "/" + (pass + fail) + " pass");
process.exit(fail ? 1 : 0);
