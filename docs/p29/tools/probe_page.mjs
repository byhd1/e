// Small CDP probe: node probe_page.mjs <url-substring-after-p29_design/> <width> [js-file]
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const rel = process.argv[2] || "index.html";
const width = Number(process.argv[3] || 1440);
const jsFile = process.argv[4];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find((t) => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception || r.result.exceptionDetails));
  return r.result?.result?.value;
};
await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: `http://127.0.0.1:8766/p29_design/${rel}?probe=${Date.now()}` });
for (let i = 0; i < 100; i++) { await sleep(80); try { if ((await ev("document.readyState")) === "complete") break; } catch (_) {} }
await sleep(600);
const expr = jsFile ? fs.readFileSync(jsFile, "utf8") : `(function(){return {title: document.title, w: innerWidth, h: document.documentElement.scrollHeight};})()`;
console.log(JSON.stringify(await ev(expr), null, 2));
ws.close();
