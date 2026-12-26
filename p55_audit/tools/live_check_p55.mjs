import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
import fs from "node:fs";
const OUT = "p12_audit/shots_live"; fs.mkdirSync(OUT, { recursive: true });
const BASE = "https://byhd1.github.io/e/";
const D1 = "2026-12-28", D2 = "2026-12-30";
const c = await connect(); let pass = 0, fail = 0; const fails = [];
const check = (n, ok, x = "") => { if (ok) { pass++; console.log("PASS", n, x); } else { fail++; fails.push(n); console.log("FAIL", n, x); } };
const norm = s => String(s || "").replace(/\s+/g, " ").trim();

async function go(lang, extra = "", vp = [1280, 1000, false], media = "light") {
  await c.viewport(vp[0], vp[1], vp[2]); await c.media(media);
  await c.nav(BASE + "?lang=" + lang + "&nostats=1" + extra + "&p55live=" + Date.now());
  await c.waitReady(); await sleep(900);
}
async function openPicker() {
  const exp = await c.ev("document.getElementById('filterToggle').getAttribute('aria-expanded') === 'true'");
  if (!exp) { await c.ev("document.getElementById('filterToggle').click(); true"); await sleep(280); }
  await c.ev("(function(){var b=document.getElementById('p55DateBtn'); if(b){b.focus(); b.click();} return !!b;})()");
  await sleep(450);
}
async function state() {
  return await c.ev(`(function(){
    var btn=document.getElementById('p55DateBtn'), ov=document.getElementById('p55Overlay');
    return {raw:(JSON.parse(document.getElementById('events-data').textContent)||[]).length,
      cards:document.querySelectorAll('#list .card').length,
      hs:[].map.call(document.querySelectorAll('.hero-stats .stat b'),function(e){return e.innerText.trim();}),
      oldInputs:document.querySelectorAll('#dateFrom,#dateTo,#applyRange').length,
      btnText:btn?btn.innerText.trim():'', rangeVal:document.getElementById('p55RangeVal').innerText,
      isSet:btn?btn.classList.contains('is-set'):false, ovHidden:ov?ov.hidden:true,
      activeId:document.activeElement?document.activeElement.id:'', url:location.href,
      count:(document.querySelector('#countLine,#count')||{}).innerText||'',
      meta:document.getElementById('metaLine')?document.getElementById('metaLine').innerText:''};
  })()`);
}

await go("zh");
const base = await state();
const rawN = base.raw, cardsN = base.cards;
check("P55 live 首页：709 raw / 跨日 668 cards / hero [668,707,38] / 无旧日期输入", base.raw === 709 && base.cards === 668 && JSON.stringify(base.hs) === JSON.stringify(["668", "707", "38"]) && base.oldInputs === 0, JSON.stringify({ ev: base.raw, cards: base.cards, hs: base.hs, old: base.oldInputs }));
check("P55 live 日期按钮初始态（选择日期 / 无 is-set / 弹层关）", base.btnText.indexOf("选择日期") >= 0 && base.isSet === false && base.ovHidden === true, JSON.stringify({ t: base.btnText, set: base.isSet, hid: base.ovHidden }));

await openPicker();
const open = await c.ev(`(function(){var ov=document.getElementById('p55Overlay'), d=ov.querySelector('.p55-dialog');
  return {hidden:ov.hidden, role:d.getAttribute('role'), modal:d.getAttribute('aria-modal'), title:document.getElementById('p55Title').innerText,
    hint:document.getElementById('p55Hint').innerText, presets:[].slice.call(document.querySelectorAll('.p55-preset')).map(function(x){return x.innerText.trim();}),
    month:document.querySelector('.p55-month').innerText, days:[].slice.call(document.querySelectorAll('.p55-day')).length,
    active:document.activeElement?document.activeElement.id:'', expand:document.getElementById('p55DateBtn').getAttribute('aria-expanded'),
    applyDis:document.getElementById('p55Apply').disabled, preview:document.getElementById('p55Preview').innerText};})()`);
check("P55 live 打开弹层：dialog/aria/焦点/4 预设/月历", open.hidden === false && open.role === "dialog" && open.modal === "true" && open.active === "p55Close" && open.expand === "true" && open.presets.length === 4 && open.days === 31 && open.applyDis === true, JSON.stringify(open));
await c.shot(`${OUT}/p55_live_zh_open_1280.png`);

await c.ev(`document.querySelector('[data-p55-iso="${D1}"]').click(); true`); await sleep(220);
const one = await c.ev(`document.getElementById('p55Preview').innerText`);
await c.ev(`document.querySelector('[data-p55-iso="${D2}"]').click(); true`); await sleep(220);
const sel = await c.ev(`(function(){return {preview:document.getElementById('p55Preview').innerText, sel:[].slice.call(document.querySelectorAll('.p55-day.sel')).map(function(x){return x.getAttribute('data-p55-iso');}), applyDis:document.getElementById('p55Apply').disabled, inRange:document.querySelectorAll('.p55-day.in-range').length};})()`);
check("P55 live 点击起止日：预览/高亮/应用可用", /2026年12月28日/.test(sel.preview) && /2026年12月30日/.test(sel.preview) && sel.sel.includes(D1) && sel.sel.includes(D2) && sel.applyDis === false && sel.inRange >= 3, JSON.stringify({ one, sel }));

await c.ev("document.getElementById('p55Apply').click(); true"); await sleep(700);
let applied = await state();
check("P55 live 应用：弹层关 / range 文本 / URL 带 from,to / 卡片减少", applied.ovHidden === true && applied.isSet === true && applied.rangeVal.indexOf("2026年12月28日") >= 0 && /[?&]from=2026-12-28/.test(applied.url) && /[?&]to=2026-12-30/.test(applied.url) && applied.cards > 0 && applied.cards < cardsN, JSON.stringify({ rv: applied.rangeVal, cards: applied.cards, url: applied.url.slice(-90) }));
await c.shot(`${OUT}/p55_live_zh_applied_1280.png`);
const filteredN = applied.cards;

await c.nav(applied.url.replace(/&p55live=\d+/, "&p55live=" + Date.now())); await c.waitReady(); await sleep(900);
const restored = await state();
check("P55 live 刷新/深链恢复：is-set / 文本 / 同卡片数", restored.isSet === true && restored.rangeVal.indexOf("2026年12月28日") >= 0 && restored.cards === filteredN, JSON.stringify({ cards: restored.cards, want: filteredN, rv: restored.rangeVal }));

const exp = await c.ev("document.getElementById('filterToggle').getAttribute('aria-expanded') === 'true'");
if (!exp) { await c.ev("document.getElementById('filterToggle').click(); true"); await sleep(250); }
await c.ev("document.getElementById('clearRange').click(); true"); await sleep(650);
const cleared = await state();
check("P55 live 清除：URL 去参数 / 卡片回全部 / 按钮回选择日期", !/[?&]from=/.test(cleared.url) && cleared.cards === cardsN && !cleared.isSet && cleared.btnText.indexOf("选择日期") >= 0, JSON.stringify({ cards: cleared.cards, btn: cleared.btnText, url: cleared.url.slice(-70) }));

// German + month navigation (month name must be localized, not numeric fallback)
await go("de", "&date=range&from=" + D1 + "&to=" + D2);
await openPicker();
const deOpen = await c.ev(`(function(){return {title:document.getElementById('p55Title').innerText, month:document.querySelector('.p55-month').innerText, preview:document.getElementById('p55Preview').innerText, apply:document.getElementById('p55Apply').innerText};})()`);
await c.ev("document.getElementById('p55Next').click(); true"); await sleep(250);
const deNext = await c.ev(`document.querySelector('.p55-month').innerText`);
const deCjk = await c.ev("(document.getElementById('main').innerText.match(/[\\u4e00-\\u9fff]/g)||[]).length");
check("P55 live DE 弹层：Dezember 2026 → Januar 2027（非数字月名），无中文残留", /Dezember 2026/.test(deOpen.month) && /Januar 2027/.test(deNext) && deCjk === 0, JSON.stringify({ deOpen, deNext, cjk: deCjk }));
await c.shot(`${OUT}/p55_live_de_open_1280.png`);

// English order + absence of old inputs
await go("en", "&date=range&from=" + D1 + "&to=" + D2);
const en = await state();
await openPicker();
const enOpen = await c.ev(`(function(){return {title:document.getElementById('p55Title').innerText, month:document.querySelector('.p55-month').innerText, preview:document.getElementById('p55Preview').innerText, apply:document.getElementById('p55Apply').innerText};})()`);
check("P55 live EN：12/28/2026 – 12/30/2026 顺序 + December 2026", en.rangeVal.indexOf("12/28/2026") >= 0 && en.rangeVal.indexOf("12/30/2026") >= 0 && /December 2026/.test(enOpen.month), JSON.stringify({ rv: en.rangeVal, enOpen }));
await c.shot(`${OUT}/p55_live_en_open_1280.png`);

// Mobile
await go("zh", "", [390, 844, true]);
await openPicker();
const mob = await c.ev(`(function(){var d=document.querySelector('.p55-dialog'); var r=d.getBoundingClientRect(); return {w:Math.round(r.width), x:Math.round(r.left), iw:innerWidth, docW:document.documentElement.scrollWidth, presets:[].slice.call(document.querySelectorAll('.p55-preset')).map(function(x){return x.innerText.trim();}).length};})()`);
check("P55 live 390：弹层铺满居中 / 无横向溢出 / 4 预设", mob.w >= 370 && mob.x >= 0 && mob.docW <= mob.iw + 1 && mob.presets === 4, JSON.stringify(mob));
await c.shot(`${OUT}/p55_live_zh_390_open.png`);
await c.ev(`document.querySelector('[data-p55-preset="tomorrow"]').click(); true`); await sleep(400);
const mobApply = await c.ev("(function(){return {ovHidden:document.getElementById('p55Overlay').hidden};})()");
await sleep(500);
const mobState = await state();
check("P55 live 390：明天预设→立即应用→URL from=to=12-28 / 弹层关 / 有卡", mobApply.ovHidden === true && mobState.ovHidden === true && /[?&]date=range/.test(mobState.url) && /[?&]from=2026-12-28/.test(mobState.url) && /[?&]to=2026-12-28/.test(mobState.url) && mobState.cards > 0, JSON.stringify({ ovHidden: mobApply.ovHidden, cards: mobState.cards, url: mobState.url.slice(-90) }));
await c.shot(`${OUT}/p55_live_zh_390_applied.png`);

// Dark
await go("zh", "&date=range&from=" + D1 + "&to=" + D2, [1280, 1000, false], "dark");
await openPicker();
const dark = await c.ev(`(function(){var d=document.querySelector('.p55-dialog'); var sd=getComputedStyle(d); var day=document.querySelector('.p55-day:not(:disabled)'); return {dark:matchMedia('(prefers-color-scheme: dark)').matches, bg:sd.backgroundColor, dayBg:day?getComputedStyle(day).backgroundColor:'', dayColor:day?getComputedStyle(day).color:''};})()`);
check("P55 live 深色：dialog 深色底且日期可读", dark.dark === true && !/^rgb\(2[45]\d, 2[45]\d, 2[45]\d\)$/.test(dark.bg) && dark.bg !== "rgb(255, 255, 255)", JSON.stringify(dark));
await c.shot(`${OUT}/p55_live_zh_dark_1280.png`);

check("P55 live 无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 3)));
console.log(`P55 LIVE: ${pass}/${pass + fail} pass` + (fails.length ? ` fails: ${fails.join(" | ")}` : ""));
await c.ws.close(); process.exit(fail ? 1 : 0);
