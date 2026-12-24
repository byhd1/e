const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
const targets=await (await fetch("http://127.0.0.1:9222/json")).json(); const page=targets.find(t=>t.type==="page");
const ws=new WebSocket(page.webSocketDebuggerUrl); let seq=0; const pending=new Map();
ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id&&pending.has(m.id)){pending.get(m.id)(m); pending.delete(m.id);}};
await new Promise((res,rej)=>{ws.onopen=res; ws.onerror=rej;});
const send=(method,params={})=>new Promise(res=>{const id=++seq; pending.set(id,res); ws.send(JSON.stringify({id,method,params}));});
const ev=async(expr)=>{const r=await send("Runtime.evaluate",{expression:expr,awaitPromise:true,returnByValue:true}); if(r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value;};
const results=[]; function check(n,c,i){results.push({n,ok:!!c}); console.log((c?"PASS ":"FAIL ")+n+(i!==undefined?" | "+i:""));}
await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setUserAgentOverride",{userAgent:""});
await send("Page.navigate",{url:"http://127.0.0.1:8765/index.html?lang=zh&tl="+Date.now()});
for(let i=0;i<30;i++){await sleep(400); if(await ev("document.querySelectorAll('#list .trip-add').length").catch(()=>0)) break;}
await ev("try{localStorage.removeItem('be_trips_v1');}catch(e){}; true");
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(700);
const hrefs=await ev("Array.from(document.querySelectorAll('#tripLinks a')).map(function(a){return a.getAttribute('href');})");
check("行程页显示出行/预订链接", hrefs.length === 9, hrefs.length + " 个");
const need=["pass.rw.by","ventusky.com","myfin.by","atlasbus.by","flightradar24.com","travel.kufar.by","search/Hostel","category/internet_cafe","kfc.by"];
check("包含全部活动页快捷链接（火车/天气/汇率/汽车/航班/酒店/青旅/网吧/KFC）", need.every(function(k){return hrefs.some(function(h){return h.indexOf(k)>=0;});}), hrefs.map(h=>h.split('/')[2]).join(", "));
const labels=await ev("Array.from(document.querySelectorAll('#tripLinks .qlink')).map(function(a){return a.textContent.trim().replace(/\\s+/g,' ');})");
check("显示中文标签", labels.some(x=>x.indexOf("酒店、民宿预订")>=0) && labels.some(x=>x.indexOf("网吧（临时过夜）")>=0), labels.slice(0,3).join(" | "));
check("链接可见", (await ev("Array.from(document.querySelectorAll('#tripLinks a')).every(function(a){return a.offsetParent!==null;})")) === true);
check("标题显示", (await ev("(document.querySelector('.trip-links-title')||{}).textContent||''")).includes("出行与预订工具"), await ev("(document.querySelector('.trip-links-title')||{}).textContent||''"));
// 切语言后克隆链接自动更新
await ev("(function(){var s=document.getElementById('langSel'); s.value='en'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()");
await sleep(700);
const labelsEn=await ev("Array.from(document.querySelectorAll('#tripLinks .qlink')).map(function(a){return a.textContent.trim().replace(/\\s+/g,' ');})");
check("切换语言后行程链接标签同步", labelsEn.some(x=>x.indexOf("Hotel & guesthouse booking")>=0) && labelsEn.some(x=>x.indexOf("Hostel booking")>=0), labelsEn.slice(0,3).join(" | "));
check("切语言后仍为 9 个链接", (await ev("document.querySelectorAll('#tripLinks a').length")) === 9);
// 切回中文 & 活动页应有原快捷链接且行程链接随区域隐藏
await ev("(function(){var s=document.getElementById('langSel'); s.value='zh'; s.dispatchEvent(new Event('change',{bubbles:true})); return true;})()");
await sleep(500);
await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(600);
check("活动页原来的快捷链接仍显示", (await ev("Array.from(document.querySelectorAll('.quick-links a.transport-link')).filter(function(a){return a.offsetParent!==null;}).length")) === 8);
check("活动页不显示行程内的链接区", (await ev("!document.getElementById('tripLinks').offsetParent")) === true);
await ev("try{localStorage.clear();}catch(e){}; true");
const bad=results.filter(r=>!r.ok); console.log("\n==== "+(results.length-bad.length)+"/"+results.length+" 通过 ====");
ws.close(); process.exit(bad.length?2:0);
