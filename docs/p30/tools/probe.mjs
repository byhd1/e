// P30 quick DOM probe at a chosen viewport. Usage: node probe.mjs [width] [height] [dpr] [mobile]
import fs from "node:fs";
const W = +(process.argv[2] || 390), H = +(process.argv[3] || 844), DPR = +(process.argv[4] || 2), MOB = (process.argv[5] || "1") === "1";
const BASE = "http://127.0.0.1:8766/p30_design/index.html";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find((t) => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expression) => { const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Page.bringToFront");
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: DPR, mobile: MOB });
await send("Page.navigate", { url: `${BASE}?probe=${Date.now()}` });
for (let i = 0; i < 120; i++) { await sleep(80); if ((await ev("document.readyState")) === "complete") break; }
await ev("(async()=>{await document.fonts.ready; await new Promise(r=>setTimeout(r,900)); return true})()");
const out = await ev(`(function(){
  function rc(sel){ var el=document.querySelector(sel); if(!el) return null; var r=el.getBoundingClientRect(); return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),right:+r.right.toFixed(1),bottom:+r.bottom.toFixed(1)}; }
  var p = document.querySelector('.promo');
  var kids = Array.from(p.children).map(function(el){ var r=el.getBoundingClientRect(); return {cls:el.className, x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1), right:+r.right.toFixed(1), bottom:+r.bottom.toFixed(1), text:(el.innerText||'').trim().replace(/\\s+/g,' ').slice(0,40)}; });
  var overlap = (function(){ var a=document.querySelector('.float-ok').getBoundingClientRect(), f=document.querySelector('.t-foot').getBoundingClientRect(), u=document.querySelectorAll('.t-foot span')[1].getBoundingClientRect(); return {floatOk:rc('.float-ok'), tfoot:rc('.t-foot'), upd: {x:+u.x.toFixed(1), y:+u.y.toFixed(1), w:+u.width.toFixed(1)}}; })();
  return { vw: innerWidth, placeholder: document.querySelector('#q').placeholder, promo: rc('.promo'), kids: kids, overlap: overlap, promoStyle: getComputedStyle(p).display };
})()`);
console.log(JSON.stringify(out, null, 2));
ws.close();
