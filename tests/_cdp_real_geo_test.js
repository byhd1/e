const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
const targets=await (await fetch("http://127.0.0.1:9222/json")).json(); const page=targets.find(t=>t.type==="page");
const ws=new WebSocket(page.webSocketDebuggerUrl); let seq=0; const pending=new Map();
ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id&&pending.has(m.id)){pending.get(m.id)(m); pending.delete(m.id);}};
await new Promise((res,rej)=>{ws.onopen=res; ws.onerror=rej;});
const send=(method,params={})=>new Promise(res=>{const id=++seq; pending.set(id,res); ws.send(JSON.stringify({id,method,params}));});
const ev=async(expr)=>{const r=await send("Runtime.evaluate",{expression:expr,awaitPromise:true,returnByValue:true}); if(r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value;};
await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setUserAgentOverride",{userAgent:"Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",platform:"iPhone"});
const trip={v:1,active:"t1",trips:[{id:"t1",title:"维捷布斯克",created:"2026-12-16",days:{"2026-12-20":{city:"Витебск",lodging:"Октябрьская улица, 10",notes:"",items:[{id:"i1",eid:"e1",custom:0,t:"测试活动",tm:"18:00",v:"",a:"ул. Ленина, 20",c:"Витебск",u:"",cat:"other",ds:"",d:"2026-12-20",sd:"",ed:"",from:"",mode:"",line:"",note:"",booking:"",done:0}]}}}]};
await send("Page.navigate",{url:"http://127.0.0.1:8765/index.html?lang=zh&r="+Date.now()});
await sleep(2500);
for(let i=0;i<25;i++){await sleep(400); if(await ev("document.querySelectorAll('#list .trip-add').length").catch(()=>0)) break;}
await ev("try{localStorage.clear();}catch(e){}; localStorage.setItem('be_trips_v1', "+JSON.stringify(JSON.stringify(trip))+"); location.href='http://127.0.0.1:8765/index.html?lang=zh&r='+Date.now(); true");
await sleep(3000);
for(let i=0;i<25;i++){await sleep(400); if(await ev("document.querySelectorAll('#list .trip-add').length").catch(()=>0)) break;}
await ev("window.__opened=[]; window.open=function(u,t){ window.__opened.push({u:String(u),t:t||''}); return {}; }; true");
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(600);
await ev("document.querySelector('#tripSection [data-act=route][data-mode=bus]').click(); true");
await sleep(7000);
const op=await ev("window.__opened[0]||null");
console.log("REAL GEO RESULT:", op?decodeURIComponent(op.u):"none");
await ev("try{localStorage.clear();}catch(e){}; true");
ws.close(); process.exit(0);
