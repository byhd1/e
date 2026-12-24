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
await send("Page.navigate",{url:"http://127.0.0.1:8765/index.html?lang=zh&mg="+Date.now()});
for(let i=0;i<30;i++){await sleep(400); if(await ev("document.querySelectorAll('#list .trip-add').length").catch(()=>0)) break;}
const trip={v:1,active:"t1",trips:[{id:"t1",title:"旧数据",created:"2026-12-04",days:{"2026-12-04":{city:"Витебск",lodging:"Октябрьская улица, 10",notes:"",items:[{id:"i1",eid:"e1",custom:0,t:"Ярмарка (进行中旧数据)",tm:"",v:"",a:"",c:"Витебск",u:"",cat:"fair",ds:"",d:"2027-01-16",sd:"2026-12-04",ed:"2027-01-16",from:"",mode:"",line:"",note:"",booking:"",done:0}]}}}]};
await ev("localStorage.clear(); localStorage.setItem('be_trips_v1', "+JSON.stringify(JSON.stringify(trip))+"); location.href='http://127.0.0.1:8765/index.html?lang=zh&mg='+Date.now(); true");
await sleep(3000);
for(let i=0;i<25;i++){await sleep(400); if(await ev("document.querySelectorAll('#list .trip-add').length").catch(()=>0)) break;}
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(800);
const today=await ev("(function(){var d=new Date(Date.now()+3*3600*1000);return d.toISOString().slice(0,10);})()");
const data=JSON.parse(await ev("localStorage.getItem('be_trips_v1')"));
const days=Object.keys(data.trips[0].days);
check("旧数据自动迁移到今天就绪", days.length===1 && days[0]===today, "today="+today+" days="+JSON.stringify(days));
check("旧日期分组不再显示", (await ev("document.querySelectorAll('#tripSection .trip-day').length"))===1 && !(await ev("(document.querySelector('#tripSection .trip-day-title')||{}).textContent||''")).includes("12月4日"), await ev("(document.querySelector('#tripSection .trip-day-title')||{}).textContent||''"));
check("迁移后住宿/城市保留", data.trips[0].days[today] && data.trips[0].days[today].lodging==="Октябрьская улица, 10" && data.trips[0].days[today].city==="Витебск", JSON.stringify(data.trips[0].days[today]&&{l:data.trips[0].days[today].lodging,c:data.trips[0].days[today].city}));
await ev("try{localStorage.clear();}catch(e){}; true");
const bad=results.filter(r=>!r.ok); console.log("\n==== "+(results.length-bad.length)+"/"+results.length+" 通过 ====");
ws.close(); process.exit(bad.length?2:0);
