// P57 · 手机端日期范围返回后保留（sessionStorage 兜底）CDP 测试
// 覆盖：筛选→URL 被清空后 reload 恢复并回写 URL；正常 reload；普通新导航不粘住；
// 清除 → 存储移除且 reload 不再恢复；点「今天」快捷芯片也清除；无 JS 异常。
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const STATUS = "p57_audit/cdp_p57_summary.json";
const KEY = "be_p57_range_v1";
const FILTER = "date=range&from=2026-12-28&to=2027-01-02";

const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok, info: info === undefined ? "" : info });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 420) : ""));
}
const state = async () => c.ev(`(function(){
  var b=document.getElementById('p55DateBtn'); var rv=document.getElementById('p55RangeVal');
  var saved=null; try{ saved=sessionStorage.getItem('${KEY}'); }catch(e){}
  return {url:location.search, cards:document.querySelectorAll('#list .card').length,
    btn:b?b.innerText.trim():null, cls:b?b.className:null, rv:rv?rv.innerText.trim():null,
    saved:saved, count:(document.getElementById('countLine')||{}).innerText||''};
})()`);
async function fresh(query) {
  await c.nav(`${BASE}?${query}&_p57=${Date.now()}`);
  await c.waitReady();
  await sleep(600);
}
async function afterReplaceReload(q) {
  await c.ev(`history.replaceState(null, '', location.pathname + ${JSON.stringify(q)}); true`);
  await c.send("Page.reload");
  await sleep(2200);
  await c.waitReady();
  await sleep(700);
}

await c.viewport(390, 844, true);
await c.media("light");

// 0. baseline + clear old session data
await fresh("lang=zh");
await c.ev("try{sessionStorage.removeItem('be_p57_range_v1');}catch(e){} true");
await c.send("Page.reload"); await sleep(2200); await c.waitReady(); await sleep(500);
const base = await state();
check("P57 基线：无筛选时 0 个已保存范围", base.saved === null && !String(base.btn).includes("–") && !String(base.btn).includes("-"), base);
const TOTAL = base.cards;
check("P57 基线：手机首屏活动正常加载", TOTAL > 100, { total: TOTAL, count: base.count });

// 1. filtered URL → range shown, saved
await fresh("lang=zh&" + FILTER);
const f1 = await state();
let saved1 = null; try { saved1 = JSON.parse(f1.saved); } catch (e) {}
const FILTERED = f1.cards;
check("P57 选定范围：按钮显示日期范围、卡片被筛选、已写入 sessionStorage", f1.cards > 0 && f1.cards < TOTAL && saved1 && saved1.from === "2026-12-28" && saved1.to === "2027-01-02" && /12月28日/.test(String(f1.rv || f1.btn)) && /1月2日/.test(String(f1.rv || f1.btn)), { cards: f1.cards, total: TOTAL, btn: f1.btn, rv: f1.rv, saved: f1.saved });

// 2. simulate returning from external source: page reloads with URL stripped of date params
await afterReplaceReload("?lang=zh");
const r1 = await state();
let savedR1 = null; try { savedR1 = JSON.parse(r1.saved); } catch (e) {}
check("P57 手机端返回（URL 无日期参数 + reload）：范围恢复、卡片仍筛选、URL 回写、存储仍在", r1.cards === FILTERED && savedR1 && savedR1.from === "2026-12-28" && savedR1.to === "2027-01-02" && /date=range/.test(r1.url) && /from=2026-12-28/.test(r1.url) && /to=2027-01-02/.test(r1.url) && r1.cls && r1.cls.includes("is-set"), { cards: r1.cards, url: r1.url, btn: r1.btn, saved: r1.saved });
await c.shot(`${OUT}/p57_390_restored.png`);

// 3. plain reload also keeps it
await c.send("Page.reload"); await sleep(2200); await c.waitReady(); await sleep(650);
const r2 = await state();
let savedR2 = null; try { savedR2 = JSON.parse(r2.saved); } catch (e) {}
check("P57 再次普通刷新：范围仍保留（不重复计数/不丢失）", r2.cards === FILTERED && savedR2 && savedR2.from === "2026-12-28" && savedR2.to === "2027-01-02" && /date=range/.test(r2.url), { cards: r2.cards, saved: r2.saved, url: r2.url });

// 4. ordinary new navigation to URL without params must NOT be sticky
await fresh("lang=zh");
const n1 = await state();
check("P57 普通新导航到无参数首页：不恢复旧范围且清掉会话存储", n1.cards === TOTAL && n1.saved === null && !/date=range/.test(n1.url), { cards: n1.cards, total: TOTAL, saved: n1.saved, url: n1.url });

// 5. filtered again → click clearRange → storage gone, unfiltered
await fresh("lang=zh&" + FILTER);
const f2 = await state();
check("P57 重新筛选后准备清除", f2.cards === FILTERED && !!f2.saved, { cards: f2.cards });
await c.ev("var cr=document.getElementById('clearRange'); if(cr) cr.click(); true");
await sleep(500);
const cl = await state();
check("P57 点清除：移除筛选并删掉会话存储", cl.cards === TOTAL && cl.saved === null && !/date=range/.test(cl.url), { cards: cl.cards, saved: cl.saved, url: cl.url });
await afterReplaceReload("?lang=zh");
const cl2 = await state();
check("P57 清除后 reload：不恢复旧范围", cl2.cards === TOTAL && cl2.saved === null && !/date=range/.test(cl2.url), { cards: cl2.cards, saved: cl2.saved, url: cl2.url });

// 6. filtered again → quick chip today → storage cleared & reload stays cleared
await fresh("lang=zh&" + FILTER);
await c.ev("var ch=document.querySelector('#dateChips .chip[data-k=\"today\"]'); if(ch) ch.click(); true");
await sleep(550);
const t1 = await state();
check("P57 点今天快捷芯片：切换为今天并删掉范围存储", t1.saved === null && !/date=range/.test(t1.url), { cards: t1.cards, saved: t1.saved, url: t1.url });
await afterReplaceReload("?lang=zh");
const t2 = await state();
check("P57 今天芯片后 reload：不会恢复旧日期范围", t2.saved === null && !/date=range/.test(t2.url) && t2.cards === TOTAL, { cards: t2.cards, total: TOTAL, saved: t2.saved, url: t2.url });

// 7. desktop unaffected for normal path
await c.viewport(1280, 1000, false);
await fresh("lang=zh");
const d1 = await state();
check("P57 桌面 1280：常规首页/范围按钮正常、无 JS 异常", d1.cards === TOTAL && d1.btn && d1.btn.length > 0, { cards: d1.cards, btn: d1.btn });
await c.shot(`${OUT}/p57_1280_home.png`);

const errs = (c.errs || []).filter((e) => !/favicon|ERR_ABORTED/i.test(e));
check("P57 全程无 JS 运行时异常", errs.length === 0, errs);
const passed = results.filter((r) => r.ok).length;
fs.writeFileSync(STATUS, JSON.stringify({ when: new Date().toISOString(), total: results.length, passed, totalCards: TOTAL, filtered: FILTERED, results }, null, 2));
console.log(`\n==== P57 CDP: ${passed}/${results.length} 通过 ====`);
process.exit(passed === results.length ? 0 : 1);
