import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const c = await connect();
const KEY = "byv_KjVHdKGeaahQy3Jba5AD";
const base = "http://127.0.0.1:8765/owner-b159195d.html";
async function open(lang) {
  await c.nav(base + "?lang=" + lang + "&_=" + Date.now() + "#k=" + KEY);
  for (let i = 0; i < 100; i++) {
    const ok = await c.ev("(function(){var d=document.getElementById('dash');return d && !d.hidden && !d.classList.contains('loading') && document.querySelectorAll('#costYearMonths tr').length>=12;})()").catch(() => false);
    if (ok) break; await sleep(250);
  }
  await sleep(500);
}
const STATE = `(function(){
  var q=function(s){return document.querySelector(s)}, qa=function(s){return Array.from(document.querySelectorAll(s))};
  var txt=function(s){var e=q(s);return e?e.innerText.replace(/\\s+/g,' ').trim():null};
  return {title:txt('#costYearTitle'), hint:txt('#costYearHint'), sel:document.getElementById('costYearMonth').value,
    opts:Array.from(document.getElementById('costYearMonth').options).map(function(o){return o.textContent}),
    statCount:qa('#costYearStats .ystat').length, kpis:qa('#costYearStats .ystat').map(function(e){return e.innerText.replace(/\\s+/g,' ').trim()}),
    monRows:qa('#costYearMonths tr').length, monNa:qa('#costYearMonths tr.na').length, monSel:qa('#costYearMonths tr.on').length,
    firstMon:txt('#costYearMonths tr'), lastMon:(function(){var a=qa('#costYearMonths tr');return a.length?a[a.length-1].innerText.replace(/\\s+/g,' ').trim():''})(),
    decRow:(function(){var r=q('#costYearMonths tr[data-month="2026-12"]');return r?r.innerText.replace(/\\s+/g,' ').trim():''})(),
    dayRows:qa('#costYearDays tr').length, dayTitle:txt('#costYearDetailTitle'), daySub:txt('#costYearDetailSub'),
    firstDay:(function(){var a=qa('#costYearDays tr');return a.length?a[0].innerText.replace(/\\s+/g,' ').trim():''})(),
    monHead:txt('#costYearMonHead'), dayHead:txt('#costYearDayHead'), note:txt('#costYearNote'),
    cstat:qa('#costStats .cstat').length, oldDays:qa('#costDays tr').length, oldBreak:qa('#costBreak tr').length,
    docW:document.documentElement.scrollWidth, iw:window.innerWidth, errs:[]
  };
})()`;
await c.viewport(1280, 1000, false); await c.media("light");
await open("zh");
const zh = await c.ev(STATE); console.log("ZH initial:", JSON.stringify(zh));
await c.ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()"); await sleep(250);
await c.shot("p48_audit/shots/p48_owner_zh_1280.png");
// select month 2026-12
await c.ev("(function(){var s=document.getElementById('costYearMonth'); s.value='2026-12'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(250);
const dec = await c.ev(STATE); console.log("ZH dec:", JSON.stringify(dec));
await c.shot("p48_audit/shots/p48_owner_zh_dec_1280.png");
// click disabled Nov -> no change
await c.ev("(function(){var b=document.querySelector('#costYearMonths tr[data-month=\"2026-11\"] .ym-btn'); if(b) b.click(); return true;})()"); await sleep(200);
const nov = await c.ev("document.getElementById('costYearMonth').value"); console.log("after disabled Nov click sel=", nov);
// select all, then click Dec row button
await c.ev("(function(){var s=document.getElementById('costYearMonth'); s.value='all'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(200);
await c.ev("(function(){var b=document.querySelector('#costYearMonths tr[data-month=\"2026-12\"] .ym-btn'); if(b) b.click(); return true;})()"); await sleep(250);
const viaRow = await c.ev("({sel:document.getElementById('costYearMonth').value, on:document.querySelectorAll('#costYearMonths tr.on').length, y:document.getElementById('costYearDetailTitle').innerText})"); console.log("via row:", JSON.stringify(viaRow));
// CSV capture
await c.ev("(function(){window.__p48blob=null;window.__p48name='';var oc=URL.createObjectURL.bind(URL);URL.createObjectURL=function(b){window.__p48blob=b;return oc(b);};HTMLAnchorElement.prototype.click=function(){window.__p48name=this.download;};return true;})()");
await c.ev("document.getElementById('costYearCsvBtn').click(); true"); await sleep(250);
const csv = await c.ev("(async function(){var t=window.__p48blob?await window.__p48blob.text():'';var ls=t.replace(/^\\ufeff/,'').trim().split(/\\r?\\n/);return {name:window.__p48name,lines:ls.length,head:ls[0],first:ls[1],last:ls[ls.length-1]};})()"); console.log("CSV:", JSON.stringify(csv));
console.log("errs zh:", JSON.stringify(c.errs));
// EN
await open("en"); const en = await c.ev(STATE); console.log("EN:", JSON.stringify(en));
const cjk = await c.ev("(function(){var t=['costYearTitle','costYearHint','costYearPick','costYearCsvBtn','costYearMonTitle','costYearMonHead','costYearMonths','costYearStats','costYearDetailTitle','costYearDetailSub','costYearDayHead','costYearDays','costYearNote'].map(function(id){var e=document.getElementById(id);return e?e.innerText:''}).join(' ');return {hasCJK:/[\\u3400-\\u9fff]/.test(t), sample:t.replace(/\\s+/g,' ').slice(0,230)};})()"); console.log("EN cjk:", JSON.stringify(cjk));
await c.ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()"); await sleep(200); await c.shot("p48_audit/shots/p48_owner_en_1280.png");
// RU
await open("ru"); const ru = await c.ev(STATE); console.log("RU:", JSON.stringify(ru));
const cjkru = await c.ev("(function(){var t=['costYearTitle','costYearHint','costYearPick','costYearCsvBtn','costYearMonTitle','costYearMonHead','costYearMonths','costYearStats','costYearDetailTitle','costYearDetailSub','costYearDayHead','costYearDays','costYearNote'].map(function(id){var e=document.getElementById(id);return e?e.innerText:''}).join(' ');return {hasCJK:/[\\u3400-\\u9fff]/.test(t), sample:t.replace(/\\s+/g,' ').slice(0,230)};})()"); console.log("RU cjk:", JSON.stringify(cjkru));
await c.shot("p48_audit/shots/p48_owner_ru_1280.png");
// mobile zh
await c.viewport(390, 844, true); await c.media("light"); await open("zh");
const m = await c.ev(STATE); console.log("M390:", JSON.stringify(m));
await c.ev("(function(){var e=document.getElementById('costYear'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-12)); return true;})()"); await sleep(250); await c.shot("p48_audit/shots/p48_owner_zh_390.png");
await c.ev("window.scrollTo(0,0); true"); await sleep(150); await c.shot("p48_audit/shots/p48_owner_zh_390_top.png");
// mobile month select & screenshot of day table
await c.ev("(function(){var s=document.getElementById('costYearMonth'); s.value='2026-12'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(250);
const mm = await c.ev("({sel:document.getElementById('costYearMonth').value, docW:document.documentElement.scrollWidth, iw:innerWidth, monHead:document.getElementById('costYearMonHead').innerText.replace(/\\n/g,' | '), dayHead:document.getElementById('costYearDayHead').innerText.replace(/\\n/g,' | ')})"); console.log("M390 dec:", JSON.stringify(mm));
await c.shot("p48_audit/shots/p48_owner_zh_390_dec.png");
console.log("errs final:", JSON.stringify(c.errs));
process.exit(0);
