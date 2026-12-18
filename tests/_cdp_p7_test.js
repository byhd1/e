// P7 日期去重 + 旧行程迁移回归（本地 8765 + Chrome 9222）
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
const ITEM0 = {id:'i-old',eid:'2841d824c20e76cfe885',custom:0,t:'Новогодний праздник «Снег! Лёд! Новый год!»',tm:'17:00',v:'',a:'',c:'Витебск',u:'https://t.me/vitebsk/18289',cat:'concert',ds:'старое описание',d:'2026-12-19',sd:'',ed:'',from:'Гостиница «Витебск»',mode:'bus',line:'1路',note:'带热茶',booking:'',done:0};
const EV19 = {city:'Витебск',lodging:'ул. Ленина 10',notes:'старая заметка',items:[ITEM0]};
const CANON_ITEM = Object.assign({}, ITEM0, {id:'i-canon',eid:'14f7570ae22074a5a248',u:'https://t.me/vitebsk/18264',d:'2026-12-18',done:1,from:'Вокзал',note:'',line:''});

await send("Page.bringToFront");
await go(390, 844, true, "?lang=zh");
await ev("try{localStorage.clear();}catch(e){}; true");
await go(390, 844, true, "?lang=zh");

// A) 构建数据：坏重复消失，原活动保留，aliases 传给前端
const a = await ev(`(function(){var ev=JSON.parse(document.getElementById('events-data').textContent||'[]');var snow=ev.filter(function(x){return /Снег! Лёд|Снег! Лёд! Новый год/.test(x.t)||x.id==='14f7570ae22074a5a248'||x.id==='2841d824c20e76cfe885';});var all=Array.from(document.querySelectorAll('#list .card')).filter(function(c){return /Снег! Лёд/.test(c.textContent);});var inDays=all.filter(function(c){return !!c.closest('.day-group');});var cards=inDays.length?inDays:all;var dg=cards[0]?cards[0].closest('.day-group'):null;var dh=dg?dg.querySelector('.dh-date'):null;var cardDay=dh?dh.textContent:'';return {n:ev.length,snow:snow.map(function(e){return {id:e.id,d:e.d,tm:e.tm,u:e.u,al:e.al,au:e.au,t:e.t};}),cards:cards.length,allCards:all.length,cardDay:cardDay};})()`);
check("P7 数据去重：线上旧数据中的 12/19 复盘重复已消失，只保留 12/18 原活动", a.snow.length === 1 && a.snow[0].id === "14f7570ae22074a5a248" && a.snow[0].d === "2026-12-18" && a.snow[0].tm === "17:00" && a.cards === 1, JSON.stringify({snow: a.snow, cards: a.cards}));
check("P7 去重别名传给前端：al 含 2841d…，au 含 18289", a.snow[0].al && a.snow[0].al.includes("2841d824c20e76cfe885") && a.snow[0].au && a.snow[0].au.includes("https://t.me/vitebsk/18289"), JSON.stringify({al: a.snow[0].al, au: a.snow[0].au}));
check("P7 该活动只出现在 12月18日 组（不在 12月19日）", a.cards === 1 && a.cardDay === "12月18日", JSON.stringify({cards: a.cards, cardDay: a.cardDay}));

// B) 旧行程条目（eid=旧重复、日期 12/19、旧 URL）→ 自动迁移到 12/18 原活动，保留计划/住宿/备注
await seedAndReload({v:1,active:'t1',trips:[{id:'t1',title:'',created:'2026-12-18',days:{'2026-12-19':EV19}}]});
const b0 = await ev(`(function(){var d=JSON.parse(localStorage.getItem('be_trips_v1'));var t=d.trips[0];var days=Object.keys(t.days);var its=days.reduce(function(a,k){return a.concat(t.days[k].items||[]);},[]);return {days:days,keys:days.map(function(k){return {k:k,city:t.days[k].city,lodging:t.days[k].lodging,notes:t.days[k].notes,n:(t.days[k].items||[]).length};}),items:its.map(function(i){return {id:i.id,eid:i.eid,u:i.u,d:i.d,t:i.t,from:i.from,mode:i.mode,line:i.line,note:i.note,done:i.done};}),tab:document.getElementById('tabTripBtn').textContent};})()`);
check("P7 打开任意页即迁移旧行程：12/19 → 12/18，eid/URL/标题/日期更新", b0.days.length === 1 && b0.days[0] === "2026-12-18" && b0.items[0].eid === "14f7570ae22074a5a248" && b0.items[0].u === "https://t.me/vitebsk/18264" && b0.items[0].d === "2026-12-18" && /Новогодний праздник/.test(b0.items[0].t), JSON.stringify(b0));
check("P7 迁移保留用户计划字段（from/mode/line/note）与页面城市/住宿/备注", b0.items[0].from === 'Гостиница «Витебск»' && b0.items[0].mode === 'bus' && b0.items[0].line === '1路' && b0.items[0].note === '带热茶' && b0.keys[0].city === 'Витебск' && b0.keys[0].lodging === 'ул. Ленина 10' && b0.keys[0].notes === 'старая заметка', JSON.stringify(b0.keys[0]));
// trip tab 展示
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(600);
const b1 = await ev("({days:document.querySelectorAll('#tripBody .trip-day').length,item:document.querySelectorAll('#tripBody .trip-item').length,date:(document.querySelector('#tripBody .trip-day .dh-date')||{}).textContent||'',title:(document.querySelector('#tripBody .trip-item-title')||{}).textContent||'',saved:JSON.parse(localStorage.getItem('be_trips_v1')).trips[0].days['2026-12-19']?true:false})");
check("P7 行程页显示 12月18日 原活动，旧 12/19 日期不存在", b1.days === 1 && b1.item === 1 && b1.date === "12月18日" && /Новогодний праздник/.test(b1.title) && b1.saved === false, JSON.stringify(b1));

// C) 同一行程里若同时有 12/18 原活动 + 12/19 重复 → 合并成一条，保留两边的计划信息
await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(250);
await seedAndReload({v:1,active:'t1',trips:[{id:'t1',title:'',created:'2026-12-18',days:{'2026-12-18':{city:'Витебск',lodging:'',notes:'',items:[CANON_ITEM]},'2026-12-19':{city:'',lodging:'',notes:'',items:[ITEM0]}}}]});
await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(600);
const c = await ev(`(function(){var d=JSON.parse(localStorage.getItem('be_trips_v1')).trips[0];var ks=Object.keys(d.days);var its=ks.reduce(function(a,k){return a.concat(d.days[k].items||[]);},[]);return {days:ks,items:its.length,it:its[0]?{eid:its[0].eid,done:its[0].done,from:its[0].from,line:its[0].line,note:its[0].note}:null,domItems:document.querySelectorAll('#tripBody .trip-item').length,domDays:document.querySelectorAll('#tripBody .trip-day').length};})()`);
check("P7 同一旧行程同时含两份 (18/19) → 自动合成 1 条，保留 done/计划字段", c.days.length === 1 && c.days[0] === "2026-12-18" && c.items === 1 && c.it && c.it.eid === "14f7570ae22074a5a248" && c.it.done === 1 && c.it.from === "Вокзал" && c.it.line === "1路" && c.it.note === "带热茶" && c.domItems === 1, JSON.stringify(c));

// D) 普通事件 + 自定义条目不受影响；旧重复迁移到 18，自定义留在 19
const other = await ev("(function(){var e=JSON.parse(document.getElementById('events-data').textContent||'[]').filter(function(x){return x.id!=='14f7570ae22074a5a248'&&x.d==='2026-12-18'&&x.tm;})[0];return e?{id:e.id,t:e.t,tm:e.tm,d:e.d,c:e.c,u:e.u}:null;})()");
if (other) {
  const custom = {id:'c1',eid:'',custom:1,t:'买纪念品',tm:'',v:'',a:'',c:'',u:'',cat:'other',ds:'',d:'2026-12-19',sd:'',ed:'',from:'',mode:'',line:'',note:'',booking:'',done:0};
  const oi = {id:'i-other',eid:other.id,custom:0,t:other.t,tm:other.tm,v:'',a:'',c:other.c||'',u:other.u,cat:'other',ds:'',d:other.d,sd:'',ed:'',from:'',mode:'',line:'',note:'',booking:'',done:0};
  await ev("document.getElementById('tabEventsBtn').click(); true"); await sleep(200);
  await seedAndReload({v:1,active:'t1',trips:[{id:'t1',title:'',created:'2026-12-18',days:{'2026-12-19':{city:'',lodging:'',notes:'',items:[ITEM0,custom]},'2026-12-18':{city:other.c||'',lodging:'',notes:'',items:[oi]}}}]});
  await ev("document.getElementById('tabTripBtn').click(); true"); await sleep(700);
  const d = await ev(`(function(){var t=JSON.parse(localStorage.getItem('be_trips_v1')).trips[0];var ks=Object.keys(t.days);return {days:ks,customOn:ks.filter(function(k){return (t.days[k].items||[]).some(function(i){return i.custom===1;});}),oldOn:ks.filter(function(k){return (t.days[k].items||[]).some(function(i){return i.eid==='14f7570ae22074a5a248';});}),otherOn:ks.filter(function(k){return (t.days[k].items||[]).some(function(i){return i.eid===${JSON.stringify(other.id)};});}),dom:document.querySelectorAll('#tripBody .trip-item').length,otherTitle:${JSON.stringify(other.t.slice(0,20))}};})()`);
  check("P7 迁移不误伤普通活动与自定义条目（普通仍在 18；自定义留 19；旧重复归 18）", d.days.length === 2 && d.customOn.length === 1 && d.customOn[0] === "2026-12-19" && d.otherOn.length === 1 && d.otherOn[0] === other.d && d.oldOn.length === 1 && d.oldOn[0] === "2026-12-18" && d.dom === 3, JSON.stringify({days: d.days, customOn: d.customOn, oldOn: d.oldOn, otherOn: d.otherOn, dom: d.dom}));
}
check("全程无 JS 运行时异常", errs.length === 0, JSON.stringify(errs));
const passed = results.filter(r => r.ok).length;
console.log(`\n==== ${passed}/${results.length} 通过 ====`);
if (passed !== results.length) { console.log("失败项:", results.filter(r => !r.ok).map(r => r.name).join("; ")); process.exit(1); }
ws.close(); process.exit(0);
