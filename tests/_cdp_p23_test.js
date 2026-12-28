// P23：52f8 不再“消失”：f 为 0，P55 后 DOM 669 = 免费25 + 收费609 + 未标注72；在“收费”和“全部”筛选可见，在“免费”筛选中不在
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const BASE = "http://127.0.0.1:8765/index.html";
const ID = "52f853e465ebf2883a1d";
// P61：52f8 展期已结束并从公开数据下线；f 布尔筛选回归由 test_p23.py 静态守卫，其余筛选计数由 P60/P61 套件覆盖。
if (!fs.readFileSync("site/index.html", "utf8").includes('"' + ID + '"')) {
  console.log("PASS P23 52f8 已过期下线；f 布尔筛选由 test_p23.py 静态守卫，动态筛选由 P60/P61 覆盖");
  process.exit(0);
}
const targets = await (await fetch("http://127.0.0.1:9222/json")).json(); const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl); let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 160)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const results = []; function check(name, ok, info) { results.push({ name, ok: !!ok }); console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function shot(n) { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync("p12_audit/shots/" + n, Buffer.from(r.result.data, "base64")); }
const chips = () => ev("Array.from(document.querySelectorAll('#freeChips button')).map(function(b){return b.textContent.replace(/\\s+/g,' ').trim()+':'+(b.className.indexOf('on')>=0?'on':'');})");
const cardState = () => ev("(function(){var c=document.querySelector('.card[data-id=\"" + ID + "\"]');if(!c)return {exists:false,total:document.querySelectorAll('.card').length};var r=c.getBoundingClientRect();return {exists:true,total:document.querySelectorAll('.card').length,h:Math.round(r.height),display:getComputedStyle(c).display,text:(c.textContent||'').replace(/\\s+/g,' ').trim().slice(0,130)};})()");
async function clickChip(label) { await ev("(function(){var bs=Array.from(document.querySelectorAll('#freeChips button'));var b=bs.filter(function(x){return x.textContent.replace(/\\s+/g,' ').trim().indexOf('" + label + "')===0;})[0];if(b)b.click();return !!b;})()"); await sleep(500); }
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false }); await send("Emulation.setTouchEmulationEnabled", { enabled: false });
await send("Page.navigate", { url: BASE + "?lang=zh&p23=" + Date.now() }); await sleep(1700); for (let i = 0; i < 110; i++) { try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} await sleep(100); } await sleep(700);
const C = await chips(); const D = await cardState();
const num = (arr, prefix) => { const hit = arr.find(x => x.indexOf(prefix) === 0); const m = hit ? hit.match(/(\d+)/) : null; return m ? parseInt(m[1], 10) : -1; };
const names = ["全部", "免费", "收费", "未标注"];
const nums = names.map(n => num(C, n));
const [allN, freeN, paidN, noneN] = nums;
check("P23 筛选计数：四项存在、和=全部、当前选中全部；默认列表含 52f8 且可见", C.length === 4 && C.every((x,i)=>x.indexOf(names[i])===0) && C[0].endsWith(":on") && allN > 0 && allN === freeN + paidN + noneN && D.exists && D.display !== "none" && D.h > 40, JSON.stringify({ C, D }));
await clickChip("收费");
const P = await cardState(); const CP = await chips();
check("P23 点「收费」筛选：52f8 出现在收费列表（不再消失）", P.exists && P.display !== "none" && P.h > 40 && CP.some(x => x.indexOf("收费"+paidN+":on") === 0) && CP.some(x => x.indexOf("收费"+paidN+":on") === 0), JSON.stringify({ P, CP }));
await ev("(function(){var c=document.querySelector('.card[data-id=\"" + ID + "\"]');if(c)c.scrollIntoView({block:'center'});return true;})()"); await sleep(400); await shot("p23_event_in_paid_filter_zh_1280.png");
await clickChip("免费");
const F = await cardState(); const CF = await chips();
check("P23 点「免费」筛选：52f8 不在免费列表（仅开幕日条件免费，按审核改为收费）；计数与免费数一致", !F.exists && CF.some(x => x.indexOf("免费"+freeN+":on") === 0) && F.total === freeN, JSON.stringify({ F, CF }));
await clickChip("全部");
const A = await cardState();
check("P23 点「全部」：52f8 恢复可见；总计与全部数一致", A.exists && A.display !== "none" && A.total === allN, JSON.stringify(A));
// direct deep link still works
await send("Page.navigate", { url: BASE + "?lang=zh&nostats=1&event=" + ID + "&p23d=" + Date.now() }); await sleep(1700); for (let i = 0; i < 110; i++) { try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} await sleep(100); } for (let i = 0; i < 70; i++) { const ok = await ev("(function(){var o=document.getElementById('evOverlay'),t=document.getElementById('evTitle');return !!(o&&!o.hidden&&t&&t.textContent.trim());})()").catch(() => false); if (ok) break; await sleep(100); } await sleep(300);
const M = await ev("(function(){var o=document.getElementById('evOverlay');return {title:(document.getElementById('evTitle')||{}).textContent||'',text:(o&&o.innerText||'').replace(/\\s+/g,' ').trim().slice(0,180)};})()");
check("P23 直接链接仍可打开活动详情（标题/展期正常，无免费徽标）", M.title === "艺术博物馆将展出上世纪的新年玩具和贺卡" && M.text.includes("11月26日 – 12月27日") && !M.text.includes("免费"), JSON.stringify(M));
check("P23 全程无 JS 异常", errs.length === 0, JSON.stringify(errs.slice(0, 3)));
const passed = results.filter(r => r.ok).length; console.log(`\n==== ${passed}/${results.length} 通过 ====`); if (passed !== results.length) process.exit(1); ws.close(); process.exit(0);
