// P7 旧行程迁移回归（数据无关版）：用当前构建里任意带 aliases 的单日活动验证 eid/URL 映射、日期迁移、去重与保留计划
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map(); const errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } if (m.method === "Runtime.exceptionThrown") errs.push(String(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "").slice(0, 180)); };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable");
const results = [];
function check(name, cond, info) { results.push({ name, ok: !!cond }); console.log((cond ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : "")); }
async function go(w, h, mobile, qs, wait = 500) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html" + qs + (qs.includes("?") ? "&" : "?") + "_=" + Date.now() });
  for (let i = 0; i < 140; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(wait);
}
async function seedAndReload(seed) {
  await ev("localStorage.setItem('be_trips_v1', " + JSON.stringify(JSON.stringify(seed)) + "); true");
  await ev("location.reload(); true");
  for (let i = 0; i < 140; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(600);
}
function plusDay(iso) { const d = new Date(iso + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + 1); return d.toISOString().slice(0, 10); }

await send("Page.bringToFront");
await go(390, 844, true, "?lang=zh");
await ev("try{localStorage.clear();}catch(e){}; true");
await go(390, 844, true, "?lang=zh");

// A) 跨日保护：12/18 复盘重复 2841d 不能因原活动过期而在 12/19 重新出现
const A = await ev(`(function(){var ev=JSON.parse(document.getElementById('events-data').textContent||'[]');var snow=ev.filter(function(x){return /Снег! Лёд/.test(x.t)||x.id==='2841d824c20e76cfe885'||x.id==='14f7570ae22074a5a248';});var aliases=ev.filter(function(x){return x.al&&x.al.length&&x.d&&(!x.sd||x.sd===x.d);});return {n:ev.length,snow:snow.map(function(e){return {id:e.id,d:e.d};}),aliasCount:aliases.length,alias:aliases[0]||null};})()`);
check("P7 跨日保护：12/19 不再出现“Снег! Лёд”复盘重复（原活动 12/18 过期后也不复活）", A.snow.length === 0, JSON.stringify(A.snow));
const T = A.alias;
check("P7 当前数据仍有带别名（al）的可迁移单日活动（用于验证旧行程映射）", !!T && Array.isArray(T.al) && T.al.length > 0, JSON.stringify(T && {id: T.id, d: T.d, al: T.al, au: T.au}));

if (T) {
  const oldDay = plusDay(T.d);
  const oldUrl = (T.au && T.au[0]) || T.u || "";
  const oldEid = T.al[0];
  const baseItem = {id:'i-old',eid:oldEid,custom:0,t:'旧活动（旧别名）',tm:T.tm||'17:00',v:'',a:'',c:T.c||'',u:oldUrl,cat:T.cat||'other',ds:'старое описание',d:oldDay,sd:'',ed:'',from:'Гостиница «Витебск»',mode:'bus',line:'1路',note:'带热茶',booking:'',done:0};
  const oldDayObj = {city:'Тест-Сити',lodging:'ул. Ленина 10',notes:'старая заметка',items:[baseItem]};

  // B) 旧 eid/URL/错误日期 → 映射到保留活动，移动日期，保留计划/住宿/备注
  await seedAndReload({v:1,active:'t1',trips:[{id:'t1',title:'',created:oldDay,days:{[oldDay]:oldDayObj}}]});
  const b0 = await ev(`(function(){var d=JSON.parse(localStorage.getItem('be_trips_v1'));var t=d.trips[0];var days=Object.keys(t.days);var its=days.reduce(function(a,k){return a.concat(t.days[k].items||[]);},[]);return {days:days,keys:days.map(function(k){return {k:k,city:t.days[k].city,lodging:t.days[k].lodging,notes:t.days[k].notes,n:(t.days[k].items||[]).length};}),items:its.map(function(i){return {id:i.id,eid:i.eid,u:i.u,d:i.d,t:i.t,from:i.from,mode:i.mode,line:i.line,note:i.note,done:i.done};}),tab:document.getElementById('tabTripBtn').textContent};})()`);
  check("P7 打开任意页即迁移旧行程：旧 eid/URL → 保留活动，日期迁到目标日", b0.days.length === 1 && b0.days[0] === T.d && b0.items[0].eid === T.id && b0.items[0].u === T.u && b0.items[0].d === T.d && b0.items[0].t === T.t, JSON.stringify({days: b0.days, item: b0.items[0], want: {id: T.id, d: T.d, u: T.u}}));
  check("P7 迁移保留用户计划字段（from/mode/line/note）与页面城市/住宿/备注", b0.items[0].from === 'Гостиница «Витебск»' && b0.items[0].mode === 'bus' && b0.items[0].line === '1路' && b0.items[0].note === '带热茶' && b0.keys[0].city === 'Тест-Сити' && b0.keys[0].lodging === 'ул. Ленина 10' && b0.keys[0].notes === 'старая заметка', JSON.stringify(b0.keys[0]));
  await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(600);
  const b1 = await ev(`(function(){var day=document.querySelector('#tripBody .trip-day');return {days:document.querySelectorAll('#tripBody .trip-day').length,item:document.querySelectorAll('#tripBody .trip-item').length,date:day?day.querySelector('.dh-date').textContent:'',title:(document.querySelector('#tripBody .trip-item-title')||{}).textContent||'',oldSaved:!!JSON.parse(localStorage.getItem('be_trips_v1')).trips[0].days[${JSON.stringify(oldDay)}]};})()`);
  check("P7 行程页显示目标日期与活动，旧日期块不再存在", b1.days === 1 && b1.item === 1 && b1.date === await ev(`window.__p1Test.date(${JSON.stringify(T.d)})`) && b1.title === T.t && b1.oldSaved === false, JSON.stringify(b1));

  // C) 同一行程里同时有“保留活动”+“旧别名”两条 → 合并成一条，保留两边的计划信息
  const canonItem = Object.assign({}, baseItem, {id:'i-canon',eid:T.id,u:T.u,d:T.d,done:1,from:'Вокзал',note:'',line:''});
  await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(250);
  await seedAndReload({v:1,active:'t1',trips:[{id:'t1',title:'',created:T.d,days:{[T.d]:{city:T.c||'',lodging:'',notes:'',items:[canonItem]},[oldDay]:{city:'',lodging:'',notes:'',items:[baseItem]}}}]});
  await ev("document.getElementById('tabTripBtn').click(); true");
  for (let i = 0; i < 30; i++) { await sleep(100); if ((await ev("document.querySelectorAll('#tripBody .trip-item').length")) > 0) break; }
  await sleep(250);
  const c = await ev(`(function(){var d=JSON.parse(localStorage.getItem('be_trips_v1')).trips[0];var ks=Object.keys(d.days);var its=ks.reduce(function(a,k){return a.concat(d.days[k].items||[]);},[]);return {days:ks,items:its.length,it:its[0]?{eid:its[0].eid,done:its[0].done,from:its[0].from,line:its[0].line,note:its[0].note}:null,domItems:document.querySelectorAll('#tripBody .trip-item').length,domDays:document.querySelectorAll('#tripBody .trip-day').length};})()`);
  check("P7 同一旧行程同时含“保留活动 + 旧别名” → 自动合成 1 条，保留 done/计划字段", c.days.length === 1 && c.days[0] === T.d && c.items === 1 && c.it && c.it.eid === T.id && c.it.done === 1 && c.it.from === 'Вокзал' && c.it.line === '1路' && c.it.note === '带热茶' && c.domItems === 1, JSON.stringify(c));

  // D) 普通事件 + 自定义条目不受影响
  const other = await ev(`(function(){var e=JSON.parse(document.getElementById('events-data').textContent||'[]').filter(function(x){return x.id!==${JSON.stringify(T.id)}&&x.d&&x.d!==${JSON.stringify(T.d)}&&x.d!==${JSON.stringify(oldDay)}&&x.tm&&(!x.sd||x.sd===x.d);})[0];return e?{id:e.id,t:e.t,tm:e.tm,d:e.d,c:e.c,u:e.u}:null;})()`);
  if (other) {
    const custom = {id:'c1',eid:'',custom:1,t:'买纪念品',tm:'',v:'',a:'',c:'',u:'',cat:'other',ds:'',d:oldDay,sd:'',ed:'',from:'',mode:'',line:'',note:'',booking:'',done:0};
    const oi = {id:'i-other',eid:other.id,custom:0,t:other.t,tm:other.tm,v:'',a:'',c:other.c||'',u:other.u,cat:'other',ds:'',d:other.d,sd:'',ed:'',from:'',mode:'',line:'',note:'',booking:'',done:0};
    await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(200);
    await seedAndReload({v:1,active:'t1',trips:[{id:'t1',title:'',created:oldDay,days:{[oldDay]:{city:'',lodging:'',notes:'',items:[baseItem, custom]},[other.d]:{city:other.c||'',lodging:'',notes:'',items:[oi]}}}]});
    await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(700);
    const d = await ev(`(function(){var t=JSON.parse(localStorage.getItem('be_trips_v1')).trips[0];var ks=Object.keys(t.days);return {days:ks,customOn:ks.filter(function(k){return (t.days[k].items||[]).some(function(i){return i.custom===1;});}),oldOn:ks.filter(function(k){return (t.days[k].items||[]).some(function(i){return i.eid===${JSON.stringify(T.id)};});}),otherOn:ks.filter(function(k){return (t.days[k].items||[]).some(function(i){return i.eid===${JSON.stringify(other.id)};});}),dom:document.querySelectorAll('#tripBody .trip-item').length};})()`);
    check("P7 迁移不误伤普通活动与自定义条目（旧别名归目标日；普通留 own 日；自定义留原日）", d.customOn.length === 1 && d.customOn[0] === oldDay && d.otherOn.length === 1 && d.otherOn[0] === other.d && d.oldOn.length === 1 && d.oldOn[0] === T.d && d.dom === 3, JSON.stringify({days: d.days, customOn: d.customOn, oldOn: d.oldOn, otherOn: d.otherOn, dom: d.dom}));
  }
}
check("全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
