// P38 CDP: 974a45 «Стеклянные браслеты Витебска» — opening-day free + conditional price note
// Local server 8765 + Chrome 9222. Real data (no network stubs).
import fs from "node:fs";
import { connect } from "../p32_audit/tools/cdp_lib.mjs";

const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const EID = "974a45fde275b29cf64f";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const check = (name, ok, extra = "") => { if (ok) { pass++; console.log("PASS", name, extra); } else { fail++; console.log("FAIL", name, extra); } };
const c = await connect();
const BASE = "http://127.0.0.1:8765/index.html";
let pni = null;
async function waitFor(fn, timeout = 9000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) { try { if (await fn()) return true; } catch (e) {} await sleep(150); }
  return false;
}
async function load(lang, extra = "") {
  await c.media("light");
  await c.nav(`${BASE}?lang=${lang}&nostats=1&${extra}&p38=${Date.now()}`);
  await c.waitReady(); await sleep(350);
}
async function openDeep(lang) {
  await c.media("light");
  await c.nav(`${BASE}?lang=${lang}&nostats=1&event=${EID}&p38d=${Date.now()}`);
  await c.waitReady();
  const ok = await waitFor(async () => (await c.ev("(function(){var o=document.getElementById('evOverlay'),t=document.getElementById('evTitle');return !!(o&&!o.hidden&&t&&t.textContent.trim());})()")), 12000);
  await sleep(300);
  return ok;
}
async function closeModal() {
  await c.ev("(function(){var o=document.getElementById('evOverlay'); if(o&&getComputedStyle(o).display!=='none'){var b=o.querySelector('.ev-close'); if(b)b.click();} return true;})()");
  await sleep(300);
}

try {
  await c.viewport(1280, 1000, false);
  // P52：974a45 是 2026-12-22 单日活动，跨日过期后从公开数据下线；
  // 专项字段由 test_p38 静态测试守；这里验证页面已无旧卡/旧价格条件残留。
  const hasEv = JSON.parse(fs.readFileSync("site/data.json", "utf8")).some(e => e.id === EID);
  if (!hasEv) {
    await load("zh");
    await c.ev("(function(){var q=document.getElementById('q');q.value='玻璃手镯';q.dispatchEvent(new Event('input',{bubbles:true}));return true;})()");
    await sleep(450);
    const z = await c.ev("({cards:document.querySelectorAll('#list .card').length,empty:!document.getElementById('empty').hidden,text:document.getElementById('list').textContent.slice(0,200)})");
    check("P38 到期：中文搜索玻璃手镯无旧卡，空态", z.cards === 0 && z.empty && !/玻璃手镯/.test(z.text), JSON.stringify(z));
    await load("en");
    await c.ev("(function(){var q=document.getElementById('q');q.value='glass bracelets';q.dispatchEvent(new Event('input',{bubbles:true}));return true;})()");
    await sleep(450);
    const ze = await c.ev("({cards:document.querySelectorAll('#list .card').length,empty:!document.getElementById('empty').hidden})");
    check("P38 到期：英文搜索无旧卡，空态", ze.cards === 0 && ze.empty, JSON.stringify(ze));
    check("P38 到期路径无 JS 运行时错误", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 3)));
    console.log(`P38 (expired path) checks: ${pass}/${pass + fail}`);
    process.exit(fail ? 1 : 0);
  }
  await load("zh");
  pni = await c.ev("(function(){var ev=JSON.parse(document.getElementById('events-data').textContent||'[]');var e=ev.filter(function(x){return x.id==='" + EID + "';})[0]||{};return e.pni||{};})()");
  check("数据注入：974a45 有 76 个语种 price_note 译文，中文/英文/俄文正确", Object.keys(pni).length === 76 && pni.zh.indexOf("12月22日") >= 0 && pni.zh.indexOf("3–5 BYN") >= 0 && pni.en.indexOf("Free on 22 December") >= 0 && pni.ru.indexOf("22 декабря") >= 0, JSON.stringify({ n: Object.keys(pni).length, zh: pni.zh }));

  // initial counts consistency (P35 fix) after P38 rebuild: hero == list count (deduped)
  const base = await c.ev("(function(){var b=document.querySelectorAll('.hero-stats .stat b');var cards=document.querySelectorAll('#list .card').length;var ev=JSON.parse(document.getElementById('events-data').textContent);return {hero:[b[0]?b[0].innerText:'',b[1]?b[1].innerText:''],cards:cards,raw:ev.length,meta:(document.getElementById('countLine')||{}).innerText||''};})()");
  check("P38 首屏数字一致：去重后 685 = hero/列表，原始 687", base.cards === 685 && base.raw === 687 && base.hero[0] === "685" && base.hero[1] === "685" && base.meta.indexOf("685") >= 0, JSON.stringify(base));

  // search the event
  await c.ev("(function(){var q=document.getElementById('q');q.value='玻璃手镯';q.dispatchEvent(new Event('input',{bubbles:true}));return true;})()");
  const found = await waitFor(async () => (await c.ev("document.querySelectorAll('#list .card').length")) === 1, 5000);
  await sleep(300);
  const card = await c.ev(`(function(){var c=document.querySelector('#list .card[data-id="${EID}"]'); if(!c) return null; var n=c.querySelector('.price-note'); var p=c.querySelector('.price'); var r=c.getBoundingClientRect(); return {found:!!c, text:c.innerText.replace(/\\s+/g,' ').trim(), price:p?p.innerText.trim():'', free:!!(p&&p.classList.contains('free')), note:n?n.innerText.trim():'', noteH:Math.round((n||{}).getBoundingClientRect?n.getBoundingClientRect().height:0), top:Math.round(r.top+window.scrollY), h:Math.round(r.height)};})()`);
  check("中文卡片：显示「免费」+ 橙色开幕日/他日票价说明，搜索 1 条命中", found && !!card && card.free && card.price === "免费" && card.note === pni.zh && card.text.indexOf("3–5 BYN") >= 0, JSON.stringify(card && {price:card.price, note:card.note, h:card.h}));
  check("中文卡片：价格说明在卡片内可见（有高度）且不截断", !!card && card.noteH >= 16, JSON.stringify({ noteH: card && card.noteH }));
  if (card) { await c.ev(`window.scrollTo(0, ${Math.max(0, card.top - 220)}); true`); await sleep(500); }
  await c.shot(OUT + "/p38_zh_card_1280.png");

  // open modal
  await c.ev(`(function(){var e=document.querySelector('#list .card[data-id="${EID}"] .card-title'); if(e)e.click(); return true;})()`);
  const openOk = await waitFor(async () => (await c.ev("(function(){var o=document.getElementById('evOverlay');return !!(o&&!o.hidden);})()")), 3000);
  await sleep(300);
  const mod = await c.ev("(function(){var o=document.getElementById('evOverlay');var n=o.querySelector('.ev-price-note');var p=o.querySelector('.ev-price');var t=document.getElementById('evTitle');var r=n?n.getBoundingClientRect():null;var tr=t?t.getBoundingClientRect():null;return {open:!o.hidden, title:t?t.innerText.trim():'', note:n?n.innerText.trim():'', price:p?p.innerText.trim():'', noteTop:r?Math.round(r.top):0, titleTop:tr?Math.round(tr.top):0, bg:n?getComputedStyle(n).backgroundColor:'', color:n?getComputedStyle(n).color:'', text:o.innerText.replace(/\\s+/g,' ').trim().slice(0,400)};})()");
  check("中文弹窗：标题/免费徽标/橙色条件说明位于标题下、字段区上方", openOk && mod.open && mod.title === "“维捷布斯克斯的玻璃手镯”".replace("斯克斯", "斯克") && mod.note === pni.zh && mod.noteTop > mod.titleTop && mod.noteTop < mod.titleTop + 140, JSON.stringify({title:mod.title,note:mod.note,noteTop:mod.noteTop,titleTop:mod.titleTop}));
  await c.shot(OUT + "/p38_zh_modal_1280.png");
  await closeModal();

  // free / paid quick-filter semantics: opening-day free event belongs to 免费, not 收费
  const chip = async (label) => { await c.ev("(function(){var bs=Array.from(document.querySelectorAll('#freeChips button'));var b=bs.filter(function(x){return x.textContent.replace(/\\s+/g,' ').trim().indexOf('" + label + "')===0;})[0];if(b)b.click();return !!b;})()"); await sleep(450); return await c.ev(`(function(){var c=document.querySelector('#list .card[data-id="${EID}"]');return {exists:!!c, shown:!!c && getComputedStyle(c).display!=='none', total:document.querySelectorAll('#list .card').length};})()`); };
  const f1 = await chip("免费");
  check("点「免费」筛选：开幕日免费的玻璃手镯出现", f1.exists && f1.shown && f1.total > 0, JSON.stringify(f1));
  const f2 = await chip("收费");
  check("点「收费」筛选：玻璃手镯不出现（其余日期收费不等于今天收费）", !f2.exists, JSON.stringify(f2));
  await chip("全部");
  const f3 = await c.ev(`(function(){var c=document.querySelector('#list .card[data-id="${EID}"]');return !!c && getComputedStyle(c).display!=='none';})()`);
  check("点「全部」筛选：玻璃手镯恢复显示", f3, "");

  // localized deep-link modal for non-base languages
  for (const lg of ["en", "ru", "de", "ja"]) {
    const ok = await openDeep(lg);
    const m = await c.ev(`(function(){var n=document.querySelector('#evOverlay .ev-price-note');var t=document.getElementById('evTitle');return {note:n?n.innerText.trim():'', title:t?t.innerText.trim():''};})()`);
    check(`${lg} 深链弹窗：条件价格说明已本地化（${(pni[lg] || "").slice(0, 34)}…）`, ok && m.note === pni[lg] && m.title.length > 2, JSON.stringify(m));
    if (lg === "en") await c.shot(OUT + "/p38_en_modal_1280.png");
    await closeModal();
  }

  // mobile 390
  await c.viewport(390, 844, true);
  await load("zh", "q=" + encodeURIComponent("玻璃手镯"));
  await sleep(500);
  const mcard = await c.ev(`(function(){var c=document.querySelector('#list .card[data-id="${EID}"]');var n=c?c.querySelector('.price-note'):null;return {exists:!!c, note:n?n.innerText.trim():'', docW:document.documentElement.scrollWidth, iw:innerWidth, h:c?Math.round(c.getBoundingClientRect().height):0};})()`);
  check("390 手机：说明文字可见、页面无横向溢出", mcard.exists && mcard.note === pni.zh && mcard.docW <= 391, JSON.stringify(mcard));
  await c.ev(`(function(){var c=document.querySelector('#list .card[data-id="${EID}"]'); if(c) window.scrollTo(0, c.getBoundingClientRect().top + window.scrollY - 100); return true;})()`);
  await sleep(450);
  await c.shot(OUT + "/p38_zh_card_390.png");
  await c.ev(`(function(){var e=document.querySelector('#list .card[data-id="${EID}"] .card-title'); if(e)e.click(); return true;})()`);
  await waitFor(async () => (await c.ev("(function(){var o=document.getElementById('evOverlay');return !!(o&&!o.hidden);})()")), 3000);
  await sleep(350);
  const mmod = await c.ev("(function(){var o=document.getElementById('evOverlay');var n=o.querySelector('.ev-price-note');return {open:!o.hidden, note:n?n.innerText.trim():'', docW:document.documentElement.scrollWidth, iw:innerWidth, scrollW:o.scrollWidth, clientW:o.clientWidth};})()");
  check("390 弹窗：条件说明可见、无横向溢出", mmod.open && mmod.note === pni.zh && mmod.docW <= 391 && mmod.scrollW <= mmod.clientW + 1, JSON.stringify({note:mmod.note,docW:mmod.docW,scrollW:mmod.scrollW,clientW:mmod.clientW}));
  await c.shot(OUT + "/p38_zh_modal_390.png");

  // dark theme
  await c.viewport(1280, 1000, false);
  await c.media("dark");
  await c.nav(`${BASE}?lang=zh&nostats=1&event=${EID}&p38k=${Date.now()}`);
  await c.waitReady();
  await waitFor(async () => (await c.ev("(function(){var o=document.getElementById('evOverlay');return !!(o&&!o.hidden);})()")), 9000);
  await sleep(600);
  const dk = await c.ev("(function(){var n=document.querySelector('#evOverlay .ev-price-note');var c=getComputedStyle(n);return {note:n?n.innerText.trim():'', bg:c.backgroundColor, color:c.color, body:getComputedStyle(document.body).backgroundColor};})()");
  check("深色模式：提示条随主题变色且文字仍为本地化说明、对比清晰", dk.note === pni.zh && dk.body === "rgb(15, 20, 28)" && dk.bg !== "rgb(251, 241, 231)" && !!dk.color, JSON.stringify(dk));
  await c.shot(OUT + "/p38_dark_modal_1280.png");

  check("全程无 JS 运行时异常", c.errs.length === 0, JSON.stringify(c.errs.slice(0, 4)));
} catch (e) {
  fail++;
  console.log("FAIL exception", e && e.stack ? e.stack : String(e));
}

console.log(`\n==== ${pass}/${pass + fail} 通过 ====`);
fs.writeFileSync("p38_audit/cdp_p38_report.json", JSON.stringify({ at: new Date().toISOString(), pass, fail, errors: c.errs.slice(0, 5) }, null, 2) + "\n");
process.exit(fail ? 1 : 0);
