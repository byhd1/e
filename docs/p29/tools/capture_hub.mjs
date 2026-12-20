// P29 direction board — screenshots + responsive checks + choice-button smoke test.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SHOTS = path.join(ROOT, "shots");
fs.mkdirSync(SHOTS, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const URL = "http://127.0.0.1:8766/p29_design/index.html";

const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find((t) => t.type === "page");
if (!page) throw new Error("No CDP page target");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0;
const pending = new Map();
let collectedErrors = [];
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  else if (m.method === "Runtime.exceptionThrown") collectedErrors.push(m.params.exceptionDetails?.text || "exception");
  else if (m.method === "Log.entryAdded" && m.params.entry.level === "error") collectedErrors.push(m.params.entry.text);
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
  await send("Page.navigate", { url: `${URL}?capture=${Date.now()}` });
  for (let i = 0; i < 120; i++) {
    await sleep(80);
    try { if ((await ev("document.readyState")) === "complete") break; } catch (_) {}
  }
  await ev("(async()=>{try{await document.fonts.ready;}catch(e){} await new Promise(r=>setTimeout(r,150)); return true})()");
  await sleep(250);
  const shot = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(SHOTS, `hub_${vp.name}.png`), Buffer.from(shot.result.data, "base64"));
  const metrics = await ev(`(function(){
    var iw = window.innerWidth;
    var all = Array.from(document.querySelectorAll('body *'));
    var bad = all.filter(function(el){
      if (el.closest('script') || el.closest('style') || el.closest('details:not([open])')) return false;
      var r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) return false;
      var cs = getComputedStyle(el);
      if (cs.position === 'fixed' || cs.visibility === 'hidden' || cs.display === 'none') return false;
      return r.right > iw + 1.5 || r.left < -1.5;
    }).slice(0, 12).map(function(el){
      var r = el.getBoundingClientRect();
      return {tag: el.tagName, cls: String(el.className).slice(0,50), left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width), text: (el.innerText||'').trim().slice(0,40)};
    });
    var dirs = Array.from(document.querySelectorAll('.dir')).map(function(d){
      var r = d.getBoundingClientRect();
      return {id: d.id, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
    });
    var imgs = Array.from(document.images).map(function(im){return {src: im.getAttribute('src'), ok: im.complete && im.naturalWidth > 0, nw: im.naturalWidth};});
    var fonts = Array.from(document.fonts || []).filter(function(f){return f.status!=='loaded'}).map(function(f){return f.family+' '+f.status;});
    return {
      viewport: iw, docW: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight,
      overflow: bad, dirs: dirs, images: imgs,
      fontStatus: fonts,
      links: document.querySelectorAll('a').length, buttons: document.querySelectorAll('button').length,
    };
  })()`);
  const lm = await send("Page.getLayoutMetrics");
  const h = Math.min(9000, Math.ceil(lm.result.cssContentSize.height));
  const full = await send("Page.captureScreenshot", {
    format: "png", captureBeyondViewport: true,
    clip: { x: 0, y: 0, width: vp.width, height: h, scale: 1 },
  });
  fs.writeFileSync(path.join(SHOTS, `hub_${vp.name}_full.png`), Buffer.from(full.result.data, "base64"));
  metrics.fullHeight = h;
  metrics.errors = collectedErrors.slice(0, 8);
  report[vp.name] = metrics;
  console.log(`hub ${vp.name}: doc ${metrics.docW}x${metrics.docH}, overflow=${metrics.overflow.length}, imgsBad=${metrics.images.filter(i=>!i.ok).length}/${metrics.images.length}, fontsNotLoaded=${metrics.fontStatus.length}, errors=${metrics.errors.length}`);
  if (metrics.overflow.length) console.log("  OVERFLOW", JSON.stringify(metrics.overflow.slice(0, 5)));
  if (metrics.errors.length) console.log("  ERRORS", metrics.errors);
}

// choice-button smoke test at 1440
await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: `${URL}?t=${Date.now()}` });
await sleep(900);
let choice = null;
try {
  choice = await ev(`(async()=>{
    var b = document.querySelector('.choose[data-choice="C"]');
    b.click();
    await new Promise(r=>setTimeout(r,500));
    return {toast: document.getElementById('toast').textContent, cls: document.getElementById('toast').className, btn: document.querySelector('.dir.c .btn.choice').textContent.trim()};
  })()`);
} catch (e) { choice = { error: String(e) }; }
report.choiceSmoke = choice;
console.log("choice smoke:", JSON.stringify(choice));
fs.writeFileSync(path.join(ROOT, "tools", "hub_capture_report.json"), JSON.stringify(report, null, 2));
console.log("report -> p29_design/tools/hub_capture_report.json");
ws.close();
