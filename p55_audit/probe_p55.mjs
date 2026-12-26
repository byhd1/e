import { connect, sleep } from '../p32_audit/tools/cdp_lib.mjs';
const c = await connect();
await c.viewport(1280, 1000, false); await c.media('light');
await c.nav('http://127.0.0.1:8765/index.html?lang=zh');
await c.waitReady(15000); await sleep(350);
const info = await c.ev(`(function(){
  var b=document.getElementById('p55DateBtn');
  return {oldInputs:document.querySelectorAll('#dateFrom,#dateTo,#applyRange').length,
    btn:!!b, text:b?b.innerText.trim():'', aria:b?b.getAttribute('aria-label'):'', clearHidden:document.getElementById('clearRange').hidden,
    modalHidden:document.getElementById('p55Overlay').hidden, p55ui: (typeof P55_UI), lang:document.documentElement.lang, cards:document.querySelectorAll('.card').length, ev:JSON.parse(document.getElementById("events-data").textContent).length};
})()`);
console.log('INFO', JSON.stringify(info));
await c.ev("document.getElementById('p55DateBtn').click(); true"); await sleep(350);
const open = await c.ev(`(function(){var ov=document.getElementById('p55Overlay'); var d=ov.querySelector('.p55-dialog'); return {hidden:ov.hidden, rect:JSON.parse(JSON.stringify(d.getBoundingClientRect())), title:document.getElementById('p55Title').innerText, hint:document.getElementById('p55Hint').innerText, preset:document.getElementById('p55Presets').innerText, month:document.querySelector('.p55-month').innerText, dows:Array.from(document.querySelectorAll('.p55-dow')).map(x=>x.innerText), days:document.querySelectorAll('.p55-day').length, disabled:document.querySelectorAll('.p55-day:disabled').length, today:document.querySelector('.p55-day.today').innerText, preview:document.getElementById('p55Preview').innerText, applyDis:document.getElementById('p55Apply').disabled};})()`);
console.log('OPEN', JSON.stringify(open));
await c.shot('p55_audit/shots/probe_open_zh_1280.png');
// pick start 2026-12-27 then end 2027-01-03
await c.ev("document.querySelector('[data-p55-iso=\"2026-12-27\"]').click(); true"); await sleep(250);
let s1 = await c.ev(`({preview:document.getElementById('p55Preview').innerText, prev: document.getElementById('p55Preview').className, rangeDays:document.querySelectorAll('.p55-day.in-range').length, applyDis:document.getElementById('p55Apply').disabled})`);
console.log('S1', JSON.stringify(s1));
await c.ev("var b=document.querySelector('[data-p55-nav=\"1\"]'); if(b) b.click(); true"); await sleep(250);
let m2 = await c.ev(`({month:document.querySelector('.p55-month').innerText, prevDis:document.getElementById('p55Prev').disabled, nextDis:document.getElementById('p55Next').disabled})`);
console.log('M2', JSON.stringify(m2));
await c.ev("document.querySelector('[data-p55-iso=\"2027-01-03\"]').click(); true"); await sleep(250);
let s2 = await c.ev(`({preview:document.getElementById('p55Preview').innerText, rangeDays:document.querySelectorAll('.p55-day.in-range').length, sel:Array.from(document.querySelectorAll('.p55-day.sel')).map(x=>x.getAttribute('data-p55-iso')), applyDis:document.getElementById('p55Apply').disabled})`);
console.log('S2', JSON.stringify(s2));
await c.shot('p55_audit/shots/probe_selected_zh_1280.png');
await c.ev("document.getElementById('p55Apply').click(); true"); await sleep(500);
let after = await c.ev(`({hidden:document.getElementById('p55Overlay').hidden, btnText:document.getElementById('p55RangeVal').innerText, btnCls:document.getElementById('p55DateBtn').className, clearHidden:document.getElementById('clearRange').hidden, count:document.getElementById('countLine').innerText, summary:document.getElementById('filterSummary').innerText, url:location.search, cards:document.querySelectorAll('.card').length, bodyCls:document.body.className})`);
console.log('AFTER', JSON.stringify(after));
await c.shot('p55_audit/shots/probe_applied_zh_1280.png');
console.log('ERRS', JSON.stringify(c.errs));
c.ws.close();


