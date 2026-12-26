import { connect, sleep } from '../p32_audit/tools/cdp_lib.mjs';
import fs from 'node:fs';
const cat = JSON.parse(fs.readFileSync('config/languages.json','utf8'));
const codes = cat.languages.map(x=>x.code);
const ymd = new Set('zh fa ko lt mn kl hu se sv eu ky ja si dv'.split(' '));
const mdy = new Set(['en','fil']);
function pad(n){return n<10?'0'+n:''+n;}
const FROM='2026-12-27', TO='2027-01-03';
function exp(code){
  if(code==='zh'||code==='ja') return '2026年12月27日 – 2027年1月3日';
  if(code==='ko') return '2026년 12월 27일 – 2027년 1월 3일';
  if(mdy.has(code)) return '12/27/2026 – 01/03/2027';
  if(ymd.has(code)) return '2026-12-27 – 2027-01-03';
  return '27.12.2026 – 03.01.2027';
}
const c=await connect();
await c.viewport(1280,1000,false); await c.media('light');
let bad=[], trunc=[], errs0=c.errs.length;
for(const code of codes){
  await c.nav(`http://127.0.0.1:8765/index.html?lang=${code}&date=range&from=${FROM}&to=${TO}`);
  if(!(await c.waitReady(12000))) { bad.push([code,'notready']); continue; }
  const r=await c.ev(`(function(){var v=document.getElementById('p55RangeVal'),b=document.getElementById('p55DateBtn'); return {t:v.innerText, a:b.getAttribute('aria-label'), o:v.scrollWidth>v.clientWidth+1, w:v.clientWidth, sw:v.scrollWidth, dir:document.documentElement.dir, lang:document.documentElement.lang};})()`);
  if(r.t!==exp(code)) bad.push([code,r.t,exp(code)]);
  if(r.o) trunc.push([code,r.w,r.sw,r.t]);
  if(r.lang!==code) bad.push([code,'html-lang',r.lang]);
}
console.log('codes',codes.length,'bad',JSON.stringify(bad));
console.log('truncated',JSON.stringify(trunc));
console.log('errs',JSON.stringify(c.errs.slice(errs0)));
c.ws.close();
