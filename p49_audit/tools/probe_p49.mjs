import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
import fs from "node:fs";
fs.mkdirSync("p49_audit/shots", { recursive: true });
const c = await connect();
const KEY = "byv_KjVHdKGeaahQy3Jba5AD";
const base = "http://127.0.0.1:8765/owner-b159195d.html";
async function open(lang) {
  await c.nav(base + "?lang=" + lang + "&_=" + Date.now() + "#k=" + KEY);
  for (let i = 0; i < 120; i++) {
    const ok = await c.ev("(function(){var d=document.getElementById('dash');return d && !d.hidden && !d.classList.contains('loading') && document.querySelectorAll('#dailyBody tr').length>=5;})()").catch(() => false);
    if (ok) break; await sleep(250);
  }
  await sleep(900);
}
const STATE = `(function(){
  var q=function(s){return document.querySelector(s)}, qa=function(s){return Array.from(document.querySelectorAll(s))};
  var txt=function(s){var e=q(s);return e?e.innerText.replace(/\\s+/g,' ').trim():null};
  var rows=qa('#dailyBody tr').map(function(tr){return Array.from(tr.children).map(function(td){return td.innerText.replace(/\\s+/g,' ').trim()})});
  return {today:txt('#sToday'), todayUv:txt('#sTodayUv'), total:txt('#sTotal'), totalUv:txt('#sTotalUv'),
    audit:txt('#metricAudit'), chartSub:txt('#chartSub'), chartPeak:txt('#chartPeak'),
    pvSum:txt('#dailyPvSum'), avg:txt('#dailyAvg'), peak:txt('#dailyPeak'), peakDate:txt('#dailyPeakDate'), uvSum:txt('#dailyUvSum'), note:txt('#dailyRangeNote'), updated:txt('#dailyUpdated'),
    head:txt('.daily-table thead'), rows:rows,
    dailyNote:txt('#dailyNote'), dailySub:txt('#dailySub'), dailyUpdated:txt('#dailyUpdated'),
    docW:document.documentElement.scrollWidth, iw:window.innerWidth,
    y:Math.round(document.getElementById('dailyPanel').getBoundingClientRect().top+window.scrollY)
  };
})()`;
await c.viewport(1280, 1000, false); await c.media("light");
await open("zh");
const zh = await c.ev(STATE); console.log("ZH:", JSON.stringify(zh));
await c.ev("(function(){var e=document.getElementById('dailyPanel'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()"); await sleep(350);
await c.shot("p49_audit/shots/p49_owner_zh_1280.png");
await c.ev("(function(){var b=document.querySelector('#dailyRanges .range[data-days=\"7\"]'); if(b) b.click(); return true;})()"); await sleep(300);
console.log("ZH 7d:", JSON.stringify(await c.ev("({on:document.querySelector('#dailyRanges .range.on').textContent.trim(), pv:document.getElementById('dailyPvSum').innerText, uv:document.getElementById('dailyUvSum').innerText, note:document.getElementById('dailyRangeNote').innerText, rows:document.querySelectorAll('#dailyBody tr').length})")));
await c.shot("p49_audit/shots/p49_owner_zh_7d_1280.png");
await c.ev("(function(){var b=document.querySelector('#dailyRanges .range[data-days=\"all\"]'); if(b) b.click(); return true;})()"); await sleep(250);
await open("en"); const en = await c.ev(STATE); console.log("EN:", JSON.stringify(en));
const cjkEn = await c.ev("(function(){var t=document.getElementById('dailyPanel').innerText;return {hasCJK:/[\\u3400-\\u9fff]/.test(t), sample:t.replace(/\\s+/g,' ').slice(0,320)};})()"); console.log("EN cjk:", JSON.stringify(cjkEn));
await c.ev("(function(){var e=document.getElementById('dailyPanel'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()"); await sleep(300); await c.shot("p49_audit/shots/p49_owner_en_1280.png");
await open("ru"); const ru = await c.ev(STATE); console.log("RU:", JSON.stringify(ru));
const cjkRu = await c.ev("(function(){var t=document.getElementById('dailyPanel').innerText;return {hasCJK:/[\\u3400-\\u9fff]/.test(t), sample:t.replace(/\\s+/g,' ').slice(0,320)};})()"); console.log("RU cjk:", JSON.stringify(cjkRu));
await c.ev("(function(){var e=document.getElementById('dailyPanel'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-18)); return true;})()"); await sleep(300); await c.shot("p49_audit/shots/p49_owner_ru_1280.png");
await c.viewport(390, 844, true); await open("zh"); const m = await c.ev(STATE); console.log("M390:", JSON.stringify(m));
await c.ev("(function(){var e=document.getElementById('dailyPanel'); window.scrollTo(0, Math.max(0, e.getBoundingClientRect().top+window.scrollY-12)); return true;})()"); await sleep(350);
await c.shot("p49_audit/shots/p49_owner_zh_390.png");
console.log("ERR:", JSON.stringify(c.errs));
process.exit(0);
