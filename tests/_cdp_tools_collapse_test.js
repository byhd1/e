import fs from "node:fs";
// 测试：出行与预订工具 收起/展开 + 状态记忆 + 语言同步
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise((res) => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
const results = [];
function check(name, cond, info) { results.push({ name, ok: !!cond }); console.log((cond ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
await send("Page.enable"); await send("Runtime.enable"); await send("Emulation.setUserAgentOverride", { userAgent: "" });
await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=zh&tc=" + Date.now() });
for (let i = 0; i < 30; i++) { await sleep(500); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
await ev("try{localStorage.clear();}catch(e){}; location.href='http://127.0.0.1:8765/index.html?lang=zh&tc='+Date.now(); true");
await sleep(2500);
for (let i = 0; i < 30; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(800);

// 默认展开
check("默认展开：9 个链接可见", (await ev("Array.from(document.querySelectorAll('#tripLinks a')).filter(function(a){return a.offsetParent!==null;}).length")) === 9);
check("默认标题/按钮为「收起 ▴」", (await ev("document.getElementById('tripToolsToggleLabel').textContent")) === "收起" && (await ev("document.getElementById('tripToolsChev').textContent")) === "▴", await ev("document.getElementById('tripToolsToggle').textContent.trim()"));
const h1 = await ev("document.getElementById('tripLinksWrap').getBoundingClientRect().height");

// 点击收起
await ev("document.getElementById('tripToolsToggle').click(); true"); await sleep(500);
check("点「收起」后链接隐藏", (await ev("document.getElementById('tripLinksWrap').classList.contains('collapsed')")) === true && (await ev("Array.from(document.querySelectorAll('#tripLinks a')).filter(function(a){return a.offsetParent!==null;}).length")) === 0);
check("按钮变为「展开 ▾」", (await ev("document.getElementById('tripToolsToggleLabel').textContent")) === "展开" && (await ev("document.getElementById('tripToolsChev').textContent")) === "▾", await ev("document.getElementById('tripToolsToggle').textContent.trim()"));
check("aria-expanded=false", (await ev("document.getElementById('tripToolsToggle').getAttribute('aria-expanded')")) === "false");
const h2 = await ev("document.getElementById('tripLinksWrap').getBoundingClientRect().height");
check("收起后占用高度明显变小（单行紧凑布局）", h2 < h1 - 25, "展开=" + Math.round(h1) + "px 收起=" + Math.round(h2) + "px");
check("状态写入 localStorage", (await ev("localStorage.getItem('be_trip_tools_collapsed')")) === "1");
const s = await send("Page.captureScreenshot", { format: "png" });
fs.writeFileSync("tests/_trip_tools_collapsed.png", Buffer.from(s.result.data, "base64"));

// 刷新后保持收起
await ev("try{localStorage.setItem('be_lang_v2','zh');}catch(e){}; true");
await send("Page.reload"); await sleep(2500);
for (let i = 0; i < 25; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(800);
check("刷新后仍保持收起", (await ev("document.getElementById('tripLinksWrap').classList.contains('collapsed')")) === true && (await ev("document.getElementById('tripToolsToggleLabel').textContent")) === "展开");

// 再次点击展开
await ev("document.getElementById('tripToolsToggle').click(); true"); await sleep(500);
check("再次点击恢复展开", (await ev("document.getElementById('tripLinksWrap').classList.contains('collapsed')")) === false && (await ev("Array.from(document.querySelectorAll('#tripLinks a')).filter(function(a){return a.offsetParent!==null;}).length")) === 9);
check("localStorage 更新为 0", (await ev("localStorage.getItem('be_trip_tools_collapsed')")) === "0");

// 语言同步
await ev("(function(){var s=document.getElementById('langSel'); s.value='en'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(700);
check("切英文后按钮为 Collapse", (await ev("document.getElementById('tripToolsToggleLabel').textContent")) === "Collapse", await ev("document.getElementById('tripToolsToggleLabel').textContent"));
await ev("document.getElementById('tripToolsToggle').click(); true"); await sleep(500);
check("切英文收起后按钮为 Expand", (await ev("document.getElementById('tripToolsToggleLabel').textContent")) === "Expand", await ev("document.getElementById('tripToolsToggleLabel').textContent"));
check("英文标题同步", ((await ev("document.querySelector('.trip-links-title').textContent"))).includes("Travel & booking tools"), await ev("document.querySelector('.trip-links-title').textContent"));

// 空行程状态下同样可用
await ev("(function(){var s=document.getElementById('langSel'); s.value='zh'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()"); await sleep(500);
await ev("document.getElementById('tripToolsToggle').click(); true"); await sleep(400); // 展开
await ev("try{localStorage.removeItem('be_trips_v1');}catch(e){}; location.reload(); true"); await sleep(2500);
for (let i = 0; i < 25; i++) { await sleep(400); if (await ev("document.querySelectorAll('#list .trip-add').length").catch(() => 0)) break; }
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(700);
check("空行程下工具区仍显示且可收起", (await ev("document.querySelectorAll('#tripLinks a').length")) === 9 && (await ev("!!document.getElementById('tripToolsToggle')")) === true);
await ev("try{localStorage.clear();}catch(e){}; true");
const bad = results.filter(r => !r.ok);
console.log("\n==== " + (results.length - bad.length) + "/" + results.length + " 通过 ====");
if (bad.length) console.log("失败项: " + bad.map(b => b.name).join("; "));
ws.close(); process.exit(bad.length ? 2 : 0);
