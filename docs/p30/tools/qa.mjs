// P30 — responsive + interaction + accessibility smoke checks (CDP, Chrome 9222, preview server 8766).
// Usage: node p30_design/tools/qa.mjs
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const BASE = "http://127.0.0.1:8766/p30_design/index.html";
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find((t) => t.type === "page");
if (!page) throw new Error("No CDP page target");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map(); let errs = [];
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  else if (m.method === "Runtime.exceptionThrown") errs.push(m.params.exceptionDetails?.text || "exception");
  else if (m.method === "Log.entryAdded" && m.params.entry.level === "error") errs.push(m.params.entry.text);
};
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expression) => {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception || r.result.exceptionDetails));
  return r.result?.result?.value;
};
await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable"); await send("Page.bringToFront");

const results = [];
function check(name, ok, detail) { results.push({ name, ok: !!ok, detail: detail === undefined ? "" : detail }); }
async function load(w, h, dpr, mobile) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: dpr, mobile });
  errs = [];
  await send("Page.navigate", { url: `${BASE}?qa=${Date.now()}` });
  for (let i = 0; i < 120; i++) { await sleep(80); if ((await ev("document.readyState")) === "complete") break; }
  await ev("(async()=>{await document.fonts.ready; await new Promise(r=>setTimeout(r,700)); return true})()");
}

// ---------- responsive checks ----------
const VPS = [
  { name: "1440", w: 1440, h: 900, dpr: 1, mob: false },
  { name: "768", w: 768, h: 1024, dpr: 1, mob: false },
  { name: "390", w: 390, h: 844, dpr: 2, mob: true },
  { name: "360", w: 360, h: 780, dpr: 2, mob: true },
];
const resp = {};
for (const vp of VPS) {
  await load(vp.w, vp.h, vp.dpr, vp.mob);
  const m = await ev(`(function(){
    function R(el){ var r=el.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom}; }
    var q=function(s){return document.querySelector(s)};
    var all=Array.from(document.querySelectorAll('body *'));
    var over=all.filter(function(el){
      if(el.closest('.skip')||el.closest('script')||el.closest('style')||el.closest('svg')) return false;
      var r=el.getBoundingClientRect(); if(r.width<2||r.height<2) return false;
      var cs=getComputedStyle(el); if(cs.position==='fixed'||cs.visibility==='hidden'||cs.display==='none') return false;
      return r.right>innerWidth+1.5||r.left<-1.5;
    }).slice(0,8).map(function(el){var r=el.getBoundingClientRect();return {cls:String(el.className).slice(0,50),right:Math.round(r.right),left:Math.round(r.left),text:(el.innerText||'').trim().slice(0,30)}});
    var p=q('.promo'), kids=Array.from(p.children).map(function(el){var rr=el.getBoundingClientRect();return {cls:String(el.className),x:+rr.left.toFixed(1),y:+rr.top.toFixed(1),w:+rr.width.toFixed(1),h:+rr.height.toFixed(1),right:+rr.right.toFixed(1),bottom:+rr.bottom.toFixed(1)}});
    var copy=q('.promo-copy'), stat=q('.promo-stat'), go=q('.promo-go');
    var pr=R(p), cr=R(copy), sr=R(stat), gr=R(go);
    var footTexts=Array.from(document.querySelectorAll('.t-foot > *')).filter(function(e){return e.innerText.trim()}).map(function(e){var r=R(e);return {txt:e.innerText,x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.w),right:Math.round(r.right)}});
    var fo=R(q('.float-ok'));
    return {
      vw:innerWidth, docW:document.documentElement.scrollWidth, docH:document.documentElement.scrollHeight, over:over,
      placeholder:q('#q').placeholder,
      fonts:Array.from(document.fonts).filter(function(f){return f.status==='loaded'}).length,
      fontBad:Array.from(document.fonts).filter(function(f){return f.status!=='loaded'}).length,
      cards:document.querySelectorAll('.ev').length,
      txt:{h1:q('h1').innerText, foot:q('.t-foot').innerText},
      tfoot:footTexts, floatOk:fo, floatNy:R(q('.float-ny')), today:R(q('.today')),
      promo:{rect:pr, kids:kids, copyR:cr, statR:sr, goR:gr,
        statSameRow: Math.abs((sr.y+sr.h/2)-(cr.y+cr.h/2)) < Math.max(cr.h, sr.h)/2,
        overlapCopyStat: sr.x < cr.right - 1 && sr.right > cr.x + 1 && sr.y < cr.bottom && sr.bottom > cr.y,
        childrenInside: kids.every(function(k){return k.x>=pr.x-0.6 && k.right<=pr.right+0.6 && k.y>=pr.y-0.6 && k.bottom<=pr.bottom+0.6;}),
        statShort:getComputedStyle(q('.promo-stat .stat-short')).display,
        statLong:getComputedStyle(q('.promo-stat .stat-long')).display
      },
      promoSameRow: Math.abs((sr.y+sr.h/2)-(cr.y+cr.h/2)) < Math.max(cr.h, sr.h)/2,
      // font check for CJK + Latin
      check:{inter:document.fonts.check('700 16px "Inter"'),noto:document.fonts.check('700 20px "Noto Sans SC"'),mono:document.fonts.check('500 12px "JetBrains Mono"')},
      focusable:document.querySelectorAll('a[href],button,input,[tabindex]').length
    };
  })()`);
  m.errors = errs.slice(0, 6);
  resp[vp.name] = m;
  check(`${vp.name}: no horizontal overflow`, m.over.length === 0 && m.docW <= m.vw + 1, `docW=${m.docW} vw=${m.vw} bad=${JSON.stringify(m.over)}`);
  check(`${vp.name}: fonts loaded`, m.fonts === 3 && m.fontBad === 0 && m.check.inter && m.check.noto && m.check.mono, `loaded=${m.fonts} bad=${m.fontBad} check=${JSON.stringify(m.check)}`);
  check(`${vp.name}: 3 cards + main content`, m.cards === 3 && m.txt.h1.includes("白俄罗斯") && m.txt.foot.length > 0, `cards=${m.cards}`);
  check(`${vp.name}: no JS errors`, m.errors.length === 0, JSON.stringify(m.errors));
  check(`${vp.name}: promo children inside bounds`, m.promo.childrenInside, JSON.stringify(m.promo.kids));
  check(`${vp.name}: promo copy/stat not overlapping`, !m.promo.overlapCopyStat, JSON.stringify({copy:m.promo.copyR,stat:m.promo.statR}));
  check(`${vp.name}: promo stat on same row as copy`, m.promoSameRow, JSON.stringify({copy:m.promo.copyR,stat:m.promo.statR}));
  if (vp.w <= 620) {
    check(`${vp.name}: short placeholder`, m.placeholder === "搜索活动、场馆、地址或城市…", m.placeholder);
    check(`${vp.name}: promo stat short label`, m.promo.statShort !== "none" && m.promo.statLong === "none", `short=${m.promo.statShort} long=${m.promo.statLong}`);
  } else {
    check(`${vp.name}: full placeholder`, m.placeholder.includes("支持俄语/中文"), m.placeholder);
    check(`${vp.name}: promo stat long label`, m.promo.statShort === "none" && m.promo.statLong !== "none", `short=${m.promo.statShort} long=${m.promo.statLong}`);
  }
  // footer has no hidden right update; float-ok must not cover the only footer text
  const foot = m.tfoot[0];
  const okOverlap = m.floatOk.x < foot.x + foot.w && m.floatOk.right > foot.x && m.floatOk.y < foot.y + 20 && m.floatOk.bottom > foot.y;
  check(`${vp.name}: t-foot readable & not covered by float badge`, m.tfoot.length === 1 && !okOverlap, JSON.stringify({tfoot:m.tfoot, floatOk:m.floatOk}));
}

// ---------- desktop interaction checks (1440) ----------
await load(1440, 900, 1, false);
await ev(`document.querySelector('.tab[data-tab="new"]').click()`);
let r = await ev(`(function(){var t=Array.from(document.querySelectorAll('.tab'));return {on:t.filter(function(b){return b.classList.contains('on')}).map(function(b){return b.dataset.tab}), sel:t.map(function(b){return b.getAttribute('aria-selected')}), toast:document.querySelector('#toast').innerText, shown:document.querySelector('#toast').classList.contains('show')};})()`);
check("tab click switches active + toast", JSON.stringify(r.on) === '["new"]' && r.sel.filter((x) => x === "true").length === 1 && r.shown && r.toast.includes("新活动"), JSON.stringify(r));
await ev(`document.querySelector('.tab[data-tab="events"]').click()`);

const chip = await ev(`(function(){var c=document.querySelector('.chip[data-q="周末"]')||Array.from(document.querySelectorAll('.chip')).find(function(x){return x.innerText.trim()==='周末'}); if(!c) return {err:'no chip'}; c.click(); var a=c.classList.contains('on'); c.click(); return {a:a,b:c.classList.contains('on')};})()`);
check("chip toggles on/off", chip.a === true && chip.b === false, JSON.stringify(chip));

r = await ev(`(function(){var b=document.querySelectorAll('.add')[0]; b.click(); var a={pressed:b.getAttribute('aria-pressed'),on:b.classList.contains('on'),text:b.innerText.trim(),toast:document.querySelector('#toast').innerText}; b.click(); var c={pressed:b.getAttribute('aria-pressed'),on:b.classList.contains('on'),text:b.innerText.trim()}; return {a:a,c:c};})()`);
check("add-to-trip toggles state/label/toast", r.a.on && r.a.pressed === "true" && r.a.text.includes("已加入") && r.a.toast.includes("已加入") && !r.c.on && r.c.pressed === "false" && r.c.text.includes("行程"), JSON.stringify(r));

r = await ev(`(function(){var f=document.querySelector('#q'), form=document.querySelector('#searchForm'); f.focus(); f.value='戏剧'; form.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true})); return {toast:document.querySelector('#toast').innerText, shown:document.querySelector('#toast').classList.contains('show'), val:f.value};})()`);
check("search submit shows scoped toast", r.shown && r.toast.includes("戏剧") && r.toast.includes("搜索"), JSON.stringify(r));
await ev(`document.querySelector('#q').value=''`);

r = await ev(`(function(){document.body.focus(); document.dispatchEvent(new KeyboardEvent('keydown',{key:'/',bubbles:true,cancelable:true})); var af=document.activeElement && document.activeElement.id; document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); return {focused:af, after:document.activeElement && (document.activeElement.id||document.activeElement.tagName)};})()`);
check("'/' focuses search; Escape blurs", r.focused === "q" && r.after !== "q", JSON.stringify(r));

r = await ev(`(function(){var b=document.querySelector('#filterBtn'), p=document.querySelector('#filterPop'); b.click(); var o={hidden:p.hidden, exp:b.getAttribute('aria-expanded')}; var opts=p.querySelectorAll('.fp-opt'); var grp=opts[1].parentNode; var before=Array.from(grp.querySelectorAll('.fp-opt.on')).map(function(x){return x.innerText.trim()}); opts[1].click(); var on=Array.from(grp.querySelectorAll('.fp-opt.on')).map(function(x){return x.innerText.trim()}); document.body.click(); return {o:o,before:before,on:on,afterHidden:p.hidden,expAfter:b.getAttribute('aria-expanded')};})()`);
check("filter popover opens / single-select per group / outside closes", r.o.hidden === false && r.o.exp === "true" && r.on.length === 1 && r.on[0] === "免费" && r.afterHidden === true && r.expAfter === "false", JSON.stringify(r));

r = await ev(`(function(){var t=document.querySelector('#toast'); var btns=['#langBtn','#promoBtn','#csvBtn','#moreBtn']; var out={}; btns.forEach(function(s){ var before=document.querySelector('#toast').innerText; document.querySelector(s).click(); out[s]=document.querySelector('#toast').innerText; }); return out;})()`);
check("secondary actions give feedback", r["#langBtn"].includes("76") && r["#promoBtn"].includes("104") && r["#csvBtn"].includes("CSV") && r["#moreBtn"].includes("83"), JSON.stringify(r));

r = await ev(`(function(){var s=document.querySelector('.svc-links a'); s.click(); return {toast:document.querySelector('#toast').innerText, prevented:false};})()`);
check("service link placeholder toast", r.toast.includes("外部链接") || r.toast.includes("沿用"), JSON.stringify(r));

const finalErr = errs.slice(0, 6);
check("no JS errors during interactions", finalErr.length === 0, JSON.stringify(finalErr));

// ---------- contrast checks for key readable text ----------
await load(1440, 900, 1, false);
const contrast = await ev(`(function(){
  function parse(c){var m=c.match(/rgba?\\(([^)]+)\\)/); if(!m) return null; var a=m[1].split(',').map(function(x){return parseFloat(x)}); return {r:a[0],g:a[1],b:a[2],a:a.length>3?a[3]:1};}
  function lum(c){var f=function(v){v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c.r)+.7152*f(c.g)+.0722*f(c.b);}
  function ratio(a,b){var l1=lum(a),l2=lum(b); if(l1<l2){var t=l1;l1=l2;l2=t;} return (l1+.05)/(l2+.05);}
  function bg(el, fallback){var n=el; while(n && n!==document.documentElement){var c=getComputedStyle(n).backgroundColor; if(c && c!=='rgba(0, 0, 0, 0)' && c!=='transparent'){var p=parse(c); if(p && p.a>=.9) return p;} n=n.parentElement;} return fallback;}
  var white={r:255,g:255,b:255}, f4={r:244,g:246,b:255};
  var sels=['.lead','.quote','.proof .item span','.proof .upd','.eyebrow','.brand-tag','.status','.t-head','.t-kicker','.t-cap span','.t-stats span','.t-event','.te-meta','.t-foot','.tag.trans','.tag.cat','.tag.live','.ev-addr','.ev-src','.price.plain','.price .cur','.svc-label','.svc-links a','.list-meta','.csv','.day-kicker','.day-sub','.tab:not(.on)','.tab.on','.chip:not(.on)','.chip.on','.promo p','.promo-kicker','.promo-stat span','.foot-note','.foot-brand','.ev-idx','.add','.more'];
  var out={};
  sels.forEach(function(s){var el=document.querySelector(s); if(!el) return; var cs=getComputedStyle(el); var bgc=(el.closest('.promo')?{r:16,g:26,b:55}:el.closest('.foot')?{r:248,g:249,b:253}:bg(el, white)); var c=parse(cs.color); if(!c) return; out[s]={color:cs.color,bg:bgc,ratio:+ratio(c,bgc).toFixed(2),font:cs.fontSize,weight:cs.fontWeight};});
  return out;
})()`);
const low = Object.entries(contrast).filter(([, v]) => v.ratio < 4.5).map(([k, v]) => ({ sel: k, ratio: v.ratio, font: v.font, color: v.color }));

const report = { at: new Date().toISOString(), results, passed: results.filter((x) => x.ok).length, total: results.length, responsive: resp, interactions: { contrast, low } };
fs.writeFileSync(path.join(ROOT, "tools", "qa_report.json"), JSON.stringify(report, null, 2));
for (const x of results) console.log(`${x.ok ? "PASS" : "FAIL"}  ${x.name}${x.ok ? "" : "  -> " + x.detail}`);
console.log(`\n${report.passed}/${report.total} checks passed`);
console.log("contrast <4.5:", low.map((x) => `${x.sel} ${x.ratio} @${x.font}`).join(" | ") || "none");
ws.close();
if (report.passed !== report.total) process.exit(1);
