// P29 design baseline probe: current site screenshots + key DOM/content facts.
import fs from "node:fs";
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const targets = await (await fetch("http://127.0.0.1:9222/json")).json();
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const send = (method, params = {}) => new Promise(res => { const id = ++seq; pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails.exception)); return r.result?.result?.value; };
await send("Page.enable"); await send("Runtime.enable");
const SHOTS = "p29_design/shots";
fs.mkdirSync(SHOTS, { recursive: true });
async function go(lang, w = 1440, h = 900, mobile = false) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile: !!mobile });
  await send("Page.navigate", { url: "http://127.0.0.1:8765/index.html?lang=" + lang + "&nostats=1&_=" + Date.now() });
  for (let i = 0; i < 100; i++) { await sleep(80); try { if (await ev("!!window.__p1Ready")) break; } catch (e) {} }
  await sleep(600);
}
async function shot(name) {
  const r = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(SHOTS + "/" + name, Buffer.from(r.result.data, "base64"));
  console.log("SHOT " + name);
}
async function shotFull(name) {
  const m = await send("Page.getLayoutMetrics");
  const h = Math.min(12000, Math.ceil(m.result.cssContentSize.height));
  const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { x: 0, y: 0, width: 1440, height: h, scale: 1 } });
  fs.writeFileSync(SHOTS + "/" + name, Buffer.from(r.result.data, "base64"));
  console.log("SHOT " + name + " h=" + h);
}
await send("Page.bringToFront");
await ev("try{localStorage.clear();}catch(e){}; true");

await go("zh");
await shot("baseline_zh_1440.png");
if (true) {
  const info = await ev(`(function(){
    function tx(el){return el?el.innerText.trim():null}
    function cs(sel,p){var e=document.querySelector(sel);if(!e)return null;var c=getComputedStyle(e);return p?c[p]:{font:c.fontFamily,size:c.fontSize,weight:c.fontWeight,lh:c.lineHeight,color:c.color,bg:c.backgroundColor,ls:c.letterSpacing}};
    var main=document.getElementById('main');
    var keys=[]; for(var i=0;i<Math.min(18,main.children.length);i++){var ch=main.children[i]; keys.push({tag:ch.tagName,id:ch.id,cls:ch.className,text:tx(ch).slice(0,140)});}
    var btns=Array.from(document.querySelectorAll('button,a')).slice(0,0);
    var d=window.DATA&&window.DATA.zh||{};
    return {
      title:document.title, htmlLang:document.documentElement.lang,
      keys:keys,
      siteTitle:tx(document.getElementById('siteTitle')), sub:tx(document.getElementById('subLine')),
      searchPh:document.getElementById('q')?.getAttribute('placeholder'),
      tabs:Array.from(document.querySelectorAll('.tabs .tab')).map(x=>x.innerText.trim()),
      chips:Array.from(document.querySelectorAll('.chips .chip,.chip')).slice(0,20).map(x=>x.innerText.trim()),
      stats:Array.from(document.querySelectorAll('.stat,.stats *')).slice(0,20).map(x=>tx(x)),
      cards:Array.from(document.querySelectorAll('#list .card')).slice(0,3).map(x=>x.innerText.trim().slice(0,350)),
      cardHTML:document.querySelector('#list .card')?.outerHTML.slice(0,1200),
      fonts:{title:cs('#siteTitle'), h1:cs('h1'), body:cs('body'), card:cs('#list .card')},
      cssVars:['--bg','--paper','--ink','--accent','--blue','--muted'].map(k=>[k,getComputedStyle(document.documentElement).getPropertyValue(k)]),
      dataKeys:Object.keys(d),
      zhStrings:Object.fromEntries(Object.entries((window.UI_I18N&&window.UI_I18N.zh&&window.UI_I18N.zh.strings)||{}).slice(0,0)),
      langSel: window.__p1Test ? {lang:window.__p1Test.lang, langs:window.__p1Test.langs.length}:null,
      titleFonts: document.fonts ? Array.from(document.fonts).slice(0,10).map(f=>f.family+' '+f.status):null
    };
  })()`);
  fs.writeFileSync("p29_design/tools/baseline_info.json", JSON.stringify(info, null, 2));
  console.log(JSON.stringify(info, null, 2).slice(0, 7000));
}
await shotFull("baseline_zh_1440_full.png");

await go("ru");
await shot("baseline_ru_1440.png");
const ru = await ev(`({site:document.getElementById('siteTitle').innerText,sub:document.getElementById('subLine').innerText,ph:document.getElementById('q').getAttribute('placeholder'),tabs:Array.from(document.querySelectorAll('.tabs .tab')).map(x=>x.innerText.trim())})`);
console.log("RU", JSON.stringify(ru));

await go("zh", 390, 844, true);
await shot("baseline_zh_390.png");
ws.close();
