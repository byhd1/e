// P30 — CDP capture + responsive/overflow/font checks for the modern product-site concept.
// Usage: node p30_design/tools/capture.mjs
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SHOTS = path.join(ROOT, "shots");
fs.mkdirSync(SHOTS, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const BASE = "http://127.0.0.1:8766/p30_design/index.html";

const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find((t) => t.type === "page");
if (!page) throw new Error("No CDP page target");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0;
const pending = new Map();
let collectedErrors = [];
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) {
    pending.get(m.id)(m);
    pending.delete(m.id);
  } else if (m.method === "Runtime.exceptionThrown") {
    collectedErrors.push(m.params.exceptionDetails?.text || "exception");
  } else if (m.method === "Log.entryAdded" && m.params.entry.level === "error") {
    collectedErrors.push(m.params.entry.text);
  }
};
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => {
  const id = ++seq;
  pending.set(id, res);
  ws.send(JSON.stringify({ id, method, params }));
});
const ev = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception || r.result.exceptionDetails));
  return r.result?.result?.value;
};
await send("Page.enable");
await send("Runtime.enable");
await send("Log.enable");
await send("Page.bringToFront");

const VIEWPORTS = [
  { name: "1440", width: 1440, height: 900, dpr: 1, mobile: false },
  { name: "768", width: 768, height: 1024, dpr: 1, mobile: false },
  { name: "390", width: 390, height: 844, dpr: 2, mobile: true },
];

const report = {};
for (const vp of VIEWPORTS) {
  collectedErrors = [];
  await send("Emulation.setDeviceMetricsOverride", {
    width: vp.width, height: vp.height, deviceScaleFactor: vp.dpr, mobile: vp.mobile,
  });
  await send("Page.navigate", { url: `${BASE}?capture=${Date.now()}` });
  for (let i = 0; i < 120; i++) {
    await sleep(80);
    try { if ((await ev("document.readyState")) === "complete") break; } catch (_) {}
  }
  await ev("(async()=>{try{await document.fonts.ready;}catch(e){} await new Promise(r=>setTimeout(r,1500)); return true})()");
  await sleep(250);

  const shot = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(SHOTS, `p30_${vp.name}.png`), Buffer.from(shot.result.data, "base64"));

  const metrics = await ev(`(function(){
    var iw = window.innerWidth;
    var all = Array.from(document.querySelectorAll('body *'));
    var bad = all.filter(function(el){
      if (el.closest('.skip') || el.closest('script') || el.closest('style') || el.closest('svg')) return false;
      var r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) return false;
      var cs = getComputedStyle(el);
      if (cs.position === 'fixed' || cs.visibility === 'hidden' || cs.display === 'none') return false;
      return r.right > iw + 1.5 || r.left < -1.5;
    }).slice(0, 12).map(function(el){
      var r = el.getBoundingClientRect();
      return {tag: el.tagName, cls: String(el.className).slice(0,60), left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width), text: (el.innerText||'').trim().slice(0,40)};
    });
    function rect(sel){
      var el = document.querySelector(sel); if (!el) return null;
      var r = el.getBoundingClientRect();
      return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), bottom: Math.round(r.bottom)};
    }
    var h1 = document.querySelector('h1');
    return {
      viewport: iw, docW: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight,
      overflow: bad,
      h1: h1 ? {text: h1.innerText, rect: rect('h1'), font: getComputedStyle(h1).fontFamily, size: getComputedStyle(h1).fontSize} : null,
      rects: {nav: rect('.nav'), eyebrow: rect('.eyebrow'), lead: rect('.lead'), quote: rect('.quote'), search: rect('.search'), proof: rect('.proof'), stage: rect('.hero-stage'), today: rect('.today'), floatNy: rect('.float-ny'), floatOk: rect('.float-ok'), workspace: rect('.workspace'), wsBar: rect('.ws-bar'), quick: rect('.quick'), services: rect('.services'), promo: rect('.promo'), listTop: rect('.list-top'), dayHead: rect('.day-head'), grid: rect('.grid'), firstCard: rect('.ev'), more: rect('.more'), foot: rect('.foot')},
      cards: Array.from(document.querySelectorAll('.ev')).map(function(el){ var r = el.getBoundingClientRect(); return {w: Math.round(r.width), h: Math.round(r.height), title: el.querySelector('.ev-title').innerText, titleH: Math.round(el.querySelector('.ev-title').getBoundingClientRect().height)}; }),
      fontsLoaded: Array.from(document.fonts).filter(function(f){return f.status==='loaded'}).map(function(f){return f.family+' '+f.style+' '+f.weight;}),
      fontStatus: Array.from(document.fonts).filter(function(f){return f.status!=='loaded'}).map(function(f){return f.family+' '+f.status}),
      check: {inter: document.fonts.check('700 16px "Inter"'), noto: document.fonts.check('700 20px "Noto Sans SC"'), mono: document.fonts.check('500 12px "JetBrains Mono"')},
      h1Font: getComputedStyle(document.querySelector('h1')).fontFamily,
      h1Weight: getComputedStyle(document.querySelector('h1')).fontWeight,
      bodyFont: getComputedStyle(document.body).fontFamily,
      links: document.querySelectorAll('a').length,
      buttons: document.querySelectorAll('button').length
    };
  })()`);

  const lm = await send("Page.getLayoutMetrics");
  const h = Math.min(9000, Math.ceil(lm.result.cssContentSize.height));
  const full = await send("Page.captureScreenshot", {
    format: "png", captureBeyondViewport: true,
    clip: { x: 0, y: 0, width: vp.width, height: h, scale: 1 },
  });
  fs.writeFileSync(path.join(SHOTS, `p30_${vp.name}_full.png`), Buffer.from(full.result.data, "base64"));
  metrics.fullHeight = h;
  metrics.errors = collectedErrors.slice(0, 8);
  report[vp.name] = metrics;
  console.log(`${vp.name}: doc ${metrics.docW}x${metrics.docH}, overflow=${metrics.overflow.length}, fontsLoaded=${metrics.fontsLoaded.length}, fontsNotLoaded=${metrics.fontStatus.length}, errors=${metrics.errors.length}`);
  if (metrics.overflow.length) console.log("  OVERFLOW", JSON.stringify(metrics.overflow.slice(0, 5)));
  if (metrics.errors.length) console.log("  ERRORS", metrics.errors);
  console.log("  rects", JSON.stringify({h1: metrics.h1.rect, stage: metrics.rects.stage, today: metrics.rects.today, workspace: metrics.rects.workspace, promo: metrics.rects.promo, grid: metrics.rects.grid}));
}
fs.writeFileSync(path.join(ROOT, "tools", "capture_report.json"), JSON.stringify(report, null, 2));
console.log("report -> p30_design/tools/capture_report.json");
ws.close();
