// P57 线上验证：手机端日期范围在「URL 被清空 + reload」后恢复并回写；清除/今天/新导航不恢复。
import fs from "node:fs";
import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots_live";
fs.mkdirSync(OUT, { recursive: true });
const BASE = "https://byhd1.github.io/e/";
const KEY = "be_p57_range_v1";
const FILTER = "date=range&from=2026-12-28&to=2027-01-02";
const c = await connect();
let pass = 0, fail = 0;
const fails = [];
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
function check(name, ok, info = "") {
  if (ok) { pass++; console.log("PASS", name, info); }
  else { fail++; fails.push(name); console.log("FAIL", name, info); }
}
const state = async () => c.ev(`(function(){
  var b=document.getElementById('p55DateBtn'); var rv=document.getElementById('p55RangeVal');
  var saved=null; try{saved=sessionStorage.getItem('${KEY}');}catch(e){}
  return {url:location.search, cards:document.querySelectorAll('#list .card').length,
    btn:b?b.innerText.trim():null, rv:rv?rv.innerText.trim():null, cls:b?b.className:null,
    saved:saved, count:(document.getElementById('countLine')||{}).innerText||'',
    sw:document.documentElement.scrollWidth, iw:innerWidth,
    color:getComputedStyle(b).backgroundColor};
})()`);
async function go(q, vp = [390, 844, true], media = "light") {
  await c.viewport(vp[0], vp[1], vp[2]);
  await c.media(media);
  await c.nav(BASE + q + (q.includes("?") ? "&" : "?") + "_=" + Date.now());
  await c.waitReady(); await sleep(650);
}
async function clearedReload() {
  await c.ev("history.replaceState(null, '', location.pathname + '?lang=zh&nostats=1'); true");
  await c.send("Page.reload"); await sleep(2200); await c.waitReady(); await sleep(650);
}

await go("?lang=zh&nostats=1");
const base = await state();
check("P57 LIVE 基线：669 卡 / 无已保存范围", base.cards === 669 && base.saved === null && base.cls && base.cls.indexOf("is-set") < 0, JSON.stringify({ cards: base.cards, saved: base.saved }));
await c.shot(`${OUT}/p57_live_390_home.png`);

await go("?lang=zh&" + FILTER + "&nostats=1");
const f1 = await state();
let sv1 = null; try { sv1 = JSON.parse(f1.saved); } catch (e) {}
check("P57 LIVE 390 选定范围：169 卡、按钮/日期、写入 sessionStorage", f1.cards === 169 && /12月28日/.test(norm(f1.rv || f1.btn)) && /1月2日/.test(norm(f1.rv || f1.btn)) && sv1 && sv1.from === "2026-12-28" && sv1.to === "2027-01-02" && f1.sw <= f1.iw + 1, JSON.stringify({ cards: f1.cards, btn: f1.btn, saved: f1.saved, sw: f1.sw, iw: f1.iw }));
await c.shot(`${OUT}/p57_live_390_filtered.png`);

// 模拟手机返回：URL 被浏览器清成 ?lang=zh，reload 后应恢复
await c.ev("history.replaceState(null, '', location.pathname + '?lang=zh&nostats=1'); true");
await c.send("Page.reload"); await sleep(2300); await c.waitReady(); await sleep(700);
const r1 = await state();
let svr = null; try { svr = JSON.parse(r1.saved); } catch (e) {}
check("P57 LIVE 返回（无日期参数 reload）：169 卡恢复、URL 回写、按钮 is-set", r1.cards === 169 && /date=range/.test(r1.url) && /from=2026-12-28/.test(r1.url) && /to=2027-01-02/.test(r1.url) && svr && svr.from === "2026-12-28" && svr.to === "2027-01-02" && /is-set/.test(String(r1.cls)) && /12月28日/.test(norm(r1.rv || r1.btn)), JSON.stringify({ cards: r1.cards, url: r1.url, btn: r1.btn, saved: r1.saved, color: r1.color }));
await c.shot(`${OUT}/p57_live_390_restored.png`);

await c.send("Page.reload"); await sleep(2300); await c.waitReady(); await sleep(650);
const r2 = await state();
check("P57 LIVE 普通再刷新：169 卡仍保留", r2.cards === 169 && /date=range/.test(r2.url), JSON.stringify({ cards: r2.cards, url: r2.url }));

await go("?lang=zh&nostats=1");
const n1 = await state();
check("P57 LIVE 普通新导航无参数：不粘住旧范围（669 卡）并清存储", n1.cards === 669 && n1.saved === null && !/date=range/.test(n1.url), JSON.stringify({ cards: n1.cards, saved: n1.saved }));

await go("?lang=zh&" + FILTER + "&nostats=1");
const f2 = await state();
check("P57 LIVE 重新筛选：169 卡 + 已保存", f2.cards === 169 && !!f2.saved, JSON.stringify({ cards: f2.cards }));
await c.ev("var cr=document.getElementById('clearRange'); if(cr) cr.click(); true"); await sleep(500);
const cl = await state();
check("P57 LIVE 清除：669 卡 + 存储删除", cl.cards === 669 && cl.saved === null && !/date=today|date=range/.test(cl.url), JSON.stringify({ cards: cl.cards, saved: cl.saved, url: cl.url }));
await clearedReload();
const cl2 = await state();
check("P57 LIVE 清除后 reload：不恢复旧范围（669 卡）", cl2.cards === 669 && cl2.saved === null && !/date=range/.test(cl2.url), JSON.stringify({ cards: cl2.cards, saved: cl2.saved, url: cl2.url }));

await go("?lang=zh&" + FILTER + "&nostats=1");
await c.ev("var ch=document.querySelector('#dateChips .chip[data-k=\"today\"]'); if(ch) ch.click(); true"); await sleep(550);
const t1 = await state();
check("P57 LIVE 点今天芯片：存储删除、范围按钮复位", t1.saved === null && !/date=range/.test(t1.url) && !/is-set/.test(String(t1.cls)), JSON.stringify({ saved: t1.saved, url: t1.url, cards: t1.cards }));
await clearedReload();
const t2 = await state();
check("P57 LIVE 今天芯片后 reload：不恢复旧范围（669 卡）", t2.cards === 669 && t2.saved === null && !/date=range/.test(t2.url), JSON.stringify({ cards: t2.cards, saved: t2.saved }));

// 桌面 1280 回归 + 线上截图
await go("?lang=zh&nostats=1", [1280, 1000, false], "light");
const d = await state();
check("P57 LIVE 桌面 1280：669 卡、按钮正常、无横溢", d.cards === 669 && d.btn === "选择日期" && d.sw <= d.iw + 1, JSON.stringify({ cards: d.cards, btn: d.btn, sw: d.sw, iw: d.iw }));
await c.shot(`${OUT}/p57_live_1280_home.png`);
await go("?lang=zh&" + FILTER + "&nostats=1", [1280, 1000, false], "light");
const df = await state();
check("P57 LIVE 桌面范围深链：169 卡、按钮显示范围", df.cards === 169 && /12月28日/.test(norm(df.rv || df.btn)) && df.sw <= df.iw + 1, JSON.stringify({ cards: df.cards, btn: df.btn }));

const errs = (c.errs || []).filter((e) => !/favicon|ERR_ABORTED/i.test(e));
check("P57 LIVE 全程无 JS 运行时错误", errs.length === 0, JSON.stringify(errs.slice(0, 4)));
console.log(`P57 LIVE: ${pass}/${pass + fail} pass`);
fs.writeFileSync("p57_audit/live_check_p57_summary.json", JSON.stringify({ when: new Date().toISOString(), pass, fail, fails }, null, 2));
process.exit(fail ? 1 : 0);
