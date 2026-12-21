// P33 browser simulation: serve built site under byhd1.github.io/e/ via local port 8768,
// stub window.fetch before scripts, and verify the real page's counters in Chrome 9333.
// No request reaches Abacus: fetch is replaced with an in-page recorder.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";

const SITE = path.resolve("site");
const MIME = { ".html": "text/html; charset=utf-8", ".json": "application/json; charset=utf-8", ".js": "application/javascript", ".css": "text/css", ".png": "image/png", ".svg": "image/svg+xml", ".csv": "text/csv; charset=utf-8", ".woff2": "font/woff2", ".ico": "image/x-icon" };
const server = http.createServer((req, res) => {
  try {
    const u = new URL(req.url, "http://127.0.0.1");
    if (!u.pathname.startsWith("/e/")) { res.statusCode = 404; res.end("not found"); return; }
    let rel = decodeURIComponent(u.pathname.slice(3));
    if (rel === "" || rel === "/") rel = "/index.html";
    const fp = path.resolve(SITE, rel.replace(/^\/+/, ""));
    if (!fp.startsWith(SITE + path.sep)) { res.statusCode = 403; res.end("forbidden"); return; }
    fs.readFile(fp, (e, b) => {
      if (e) { res.statusCode = 404; res.end("not found"); return; }
      res.setHeader("Content-Type", MIME[path.extname(fp).toLowerCase()] || "application/octet-stream");
      res.end(b);
    });
  } catch (e) { res.statusCode = 500; res.end("error"); }
});
await new Promise((resolve, reject) => { server.once("error", reject); server.listen(8768, "127.0.0.1", resolve); });

const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9333/json")).json();
const page = targets.find(t => t.type === "page");
if (!page) throw new Error("no 9333 page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 200)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception || r.result.exceptionDetails)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
// Start from a clean browser state for the simulated origin (the same Chrome profile may be reused).
await send("Storage.clearDataForOrigin", { origin: "http://byhd1.github.io:8768", storageTypes: "all" });

const HOOK = `window.__hits=[];window.__failOnce=false;window.fetch=function(u,o){var s=String(u);window.__hits.push(s);if(s.indexOf('abacus.jasoncameron.dev/hit/')>=0&&window.__failOnce){window.__failOnce=false;return Promise.reject(new TypeError('simulated network error'));}return Promise.resolve(new Response('{"value":42}',{status:200,headers:{'Content-Type':'application/json'}}));};`;
await send("Page.addScriptToEvaluateOnNewDocument", { source: HOOK });
const BASE = "http://byhd1.github.io:8768/e/index.html?lang=zh";
const results = [];
function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
const keys = (hits) => hits.map(u => { const m = u.match(/\/hit\/byhd1-e-calendar\/([^?]+)/); return m ? decodeURIComponent(m[1]) : null; }).filter(Boolean);
const TODAY = new Date(Date.now() + 3 * 3600e3).toISOString().slice(0, 10);
async function waitReady() { for (let i = 0; i < 100; i++) { if (await ev("!!window.__p1Ready").catch(() => false)) return true; await sleep(120); } return false; }

await send("Page.navigate", { url: BASE + "&sim=first" });
const ready1 = await waitReady(); await sleep(1600);
const meta = await ev("({ua:navigator.userAgent,webdriver:navigator.webdriver,host:location.hostname,path:location.pathname,online:navigator.onLine,p12:window.__p12NoStats,p33:typeof window.__p33Send,ready:!!window.__p1Ready})");
const h1 = keys(await ev("window.__hits || []"));
const h1count = {}; h1.forEach(k => h1count[k] = (h1count[k] || 0) + 1);
check("正式站同域页面在仿真 Chrome 中加载（非 webdriver、非 headless UA、有统一发送器）", ready1 && meta.host === "byhd1.github.io" && meta.path.indexOf("/e/") === 0 && meta.webdriver === false && !/HeadlessChrome/i.test(meta.ua) && meta.p33 === "function" && meta.p12 === false, JSON.stringify(meta));
check("首次加载：页面打开 v2-pv-今日 恰好 1 次；旧会话 pv-total/pv-今日 各 1 次；uv-今日/uv-total 各 1 次", h1count["v2-pv-" + TODAY] === 1 && h1count["pv-total"] === 1 && h1count["pv-" + TODAY] === 1 && h1count["uv-" + TODAY] === 1 && h1count["uv-total"] === 1 && h1.length === 5, JSON.stringify(h1count) + " total=" + h1.length);
check("只发送固定计数器（无 URL/UA/个人信息等额外键）", h1.every(k => /^(v2-pv-|pv-|uv-|g-[rc]|g-[rc][fp]-)/.test(k)), JSON.stringify(h1));

// Reload same tab: v2-pv counts again (page open); legacy session / uv dedup retain once per tab/day/browser.
await send("Page.reload", { ignoreCache: true });
await waitReady(); await sleep(1600);
const h2 = keys(await ev("window.__hits || []"));
const h2count = {}; h2.forEach(k => h2count[k] = (h2count[k] || 0) + 1);
check("同标签刷新：v2-pv-今日 再计 1 次（页面打开含刷新）；pv/uv 旧口径不重复（会话 storage 去重）", h2count["v2-pv-" + TODAY] === 1 && !h2count["pv-total"] && !h2count["pv-" + TODAY] && !h2count["uv-" + TODAY] && !h2count["uv-total"] && h2.length === 1, JSON.stringify(h2count));

// ?nostats=1: no counters at all.
await send("Page.navigate", { url: BASE + "&nostats=1&sim=off" });
await waitReady(); await sleep(1500);
const h3 = keys(await ev("window.__hits || []"));
check("?nostats=1（以及本地预览/自动化等同类场景）：0 次请求", h3.length === 0, JSON.stringify(h3));

// nostats guard: even calling the helper directly on ?nostats=1 must not send.
const offline = await ev("(async function(){var n=window.__hits.length; var ok=null;try{ok=window.__p33Send('offline-probe',{maxTries:1});}catch(e){ok='err'} await new Promise(r=>setTimeout(r,200)); return {ok:ok,hits:window.__hits.length-n};})()");
check("?nostats=1 页面：即使直接调用 __p33Send 也不发送", offline.ok === false && offline.hits === 0, JSON.stringify(offline));

// Back online, normal URL; verify retry: first fetch fails, retry after 600ms succeeds.
await send("Network.emulateNetworkConditions", { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 }).catch(() => {});
await send("Page.navigate", { url: BASE + "&sim=retry" });
await waitReady(); await sleep(800);
const retryProbe = await ev("(async function(){var n=window.__hits.length; window.__failOnce=true; var ok=window.__p33Send('retry-probe',{maxTries:3}); await new Promise(r=>setTimeout(r,1100)); var h=window.__hits.slice(n).map(function(u){var m=u.match(/byhd1-e-calendar\\/([^?]+)/);return m?m[1]:u;}); return {ok:ok,hits:h};})()");
const rp = retryProbe.hits.filter(k => k === "retry-probe");
check("发送失败自动重试（首次失败，约 600ms 后重试成功；maxTries 限制生效）", retryProbe.ok === true && rp.length === 2 && retryProbe.hits.length === 2, JSON.stringify(retryProbe));

// offline guard: on a normal page, go offline and call the helper; navigator.onLine=false must short-circuit.
await send("Network.emulateNetworkConditions", { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
await sleep(300);
const offProbe = await ev("(async function(){var n=window.__hits.length; var ok=window.__p33Send('offline-probe',{maxTries:2}); await new Promise(r=>setTimeout(r,250)); return {ok:ok,hits:window.__hits.length-n,online:navigator.onLine};})()");
await send("Network.emulateNetworkConditions", { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
check("离线守卫：navigator.onLine=false 时立即不发、不排队（网络恢复前不盲目重试）", offProbe.online === false && offProbe.ok === false && offProbe.hits === 0, JSON.stringify(offProbe));

check("全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
ws.close(); server.close();
await sleep(150);
process.exit(passed === results.length ? 0 : 1);
