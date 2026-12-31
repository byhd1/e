// P55 · 日期范围选择器（日历弹层）浏览器回归
// 覆盖：触发/弹层/预设/翻月/区间/单日/交换/Esc/应用/清除/URL/语言/移动端/深色/无 JS 错
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });
const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + (typeof info === "string" ? info : JSON.stringify(info)).slice(0, 300) : ""));
}
function isoAdd(iso, n) {
  const p = iso.split("-").map(Number);
  const d = new Date(Date.UTC(p[0], p[1] - 1, p[2] + n));
  return d.toISOString().slice(0, 10);
}
function fmtIso(iso, lang) {
  const [y, m, d] = iso.split("-").map(Number);
  const p2 = (x) => String(x).padStart(2, "0");
  if (lang === "zh" || lang === "ja") return `${y}年${m}月${d}日`;
  if (lang === "ko") return `${y}년 ${m}월 ${d}일`;
  if (lang === "en" || lang === "fil") return `${p2(m)}/${p2(d)}/${y}`;
  if ("fa ko lt mn kl hu se sv eu ky ja si dv".split(" ").includes(lang)) return `${y}-${p2(m)}-${p2(d)}`;
  return `${p2(d)}.${p2(m)}.${y}`;
}
async function load(query, theme = "light", viewport = [1280, 1000, false], wait = 900) {
  await c.viewport(viewport[0], viewport[1], viewport[2]);
  await c.media(theme);
  await c.nav(`${BASE}${query}${query.includes("?") ? "&" : "?"}_=${Date.now()}`);
  await sleep(wait);
  await c.waitReady();
  await sleep(300);
}
async function openPicker() {
  const expanded = await c.ev(`document.getElementById('filterToggle').getAttribute('aria-expanded') === 'true'`);
  if (!expanded) {
    await c.ev(`document.getElementById('filterToggle').click(); true`);
    await sleep(260);
  }
  await c.ev(`(function(){var b=document.getElementById('p55DateBtn'); b.focus(); b.click(); return true;})()`);
  await sleep(320);
}
async function closePicker() {
  if (await c.ev(`!document.getElementById('p55Overlay').hidden`)) {
    await c.ev(`document.getElementById('p55Close').click(); true`);
    await sleep(200);
  }
}
async function pickIso(iso) {
  for (let i = 0; i < 8; i++) {
    const found = await c.ev(`!!document.querySelector('[data-p55-iso="${iso}"]')`);
    if (found) {
      await c.ev(`(function(){var b=document.querySelector('[data-p55-iso="${iso}"]'); b.focus(); b.click(); return true;})()`);
      await sleep(220);
      return true;
    }
    const moved = await c.ev(`(function(){
      var ds=[].slice.call(document.querySelectorAll('.p55-day'));
      if(!ds.length) return '';
      var first=ds[0].getAttribute('data-p55-iso');
      var dir=${JSON.stringify(iso)} < first ? 'p55Prev' : 'p55Next';
      var b=document.getElementById(dir);
      if(b && !b.disabled){ b.click(); return dir; }
      return '';
    })()`);
    if (!moved) return false;
    await sleep(220);
  }
  return false;
}
async function st() {
  return c.ev(`(function(){var b=document.getElementById('p55DateBtn'); return {text:document.getElementById('p55RangeVal').innerText,aria:b.getAttribute('aria-label'),expanded:b.getAttribute('aria-expanded'),isSet:b.classList.contains('is-set'),clearHidden:document.getElementById('clearRange').hidden,count:document.getElementById('countLine').innerText,summary:document.getElementById('filterSummary').innerText,url:location.search,cards:document.querySelectorAll('#list .card').length,raw:JSON.parse(document.getElementById('events-data').textContent).length,ovHidden:document.getElementById('p55Overlay').hidden};})()`);
}
async function calState() {
  return c.ev(`(function(){return {preview:document.getElementById('p55Preview').innerText,applyDis:document.getElementById('p55Apply').disabled,sel:[].map.call(document.querySelectorAll('.p55-day.sel'),function(x){return x.getAttribute('data-p55-iso');}),edgeStart:[].map.call(document.querySelectorAll('.p55-day.edge-start'),function(x){return x.getAttribute('data-p55-iso');}),edgeEnd:[].map.call(document.querySelectorAll('.p55-day.edge-end'),function(x){return x.getAttribute('data-p55-iso');}),rangeDays:document.querySelectorAll('.p55-day.in-range').length};})()`);
}

await load("?lang=zh");
const fresh = await st();
check("P55 旧双输入框已移除", (await c.ev(`document.querySelectorAll('#dateFrom,#dateTo,#applyRange').length`)) === 0);
check("P55 触发器存在且初始为未设置", fresh.text === "选择日期" && fresh.clearHidden === true && fresh.expanded === "false" && fresh.isSet === false, fresh);
check("P55 初始 725 数据 / 当前 upcoming 卡片（640–730）", fresh.raw === 725 && fresh.cards >= 640 && fresh.cards <= 730, { raw: fresh.raw, cards: fresh.cards });

await openPicker();
const open = await c.ev(`(function(){
  var ov=document.getElementById('p55Overlay'), d=ov.querySelector('.p55-dialog');
  var todayBtn=document.querySelector('.p55-day.today');
  var days=[].slice.call(document.querySelectorAll('.p55-day'));
  var en=days.filter(function(x){return !x.disabled;});
  var tIso=todayBtn?todayBtn.getAttribute('data-p55-iso'):'';
  return {hidden:ov.hidden, role:d.getAttribute('role'), modal:d.getAttribute('aria-modal'), title:document.getElementById('p55Title').innerText,
    hint:document.getElementById('p55Hint').innerText, presets:[].map.call(document.querySelectorAll('.p55-preset'),function(x){return x.innerText.trim();}),
    month:document.querySelector('.p55-month').innerText, dows:[].map.call(document.querySelectorAll('.p55-dow'),function(x){return x.innerText;}),
    nDays:days.length, nDisabled:days.filter(function(x){return x.disabled;}).length, todayIso:tIso,
    todayCls:todayBtn?todayBtn.className:'', prevDis:document.getElementById('p55Prev').disabled, nextDis:document.getElementById('p55Next').disabled,
    activeId:document.activeElement?document.activeElement.id:'', triggerExpanded:document.getElementById('p55DateBtn').getAttribute('aria-expanded'),
    bodyCls:document.body.className, applyDis:document.getElementById('p55Apply').disabled, preview:document.getElementById('p55Preview').innerText,
    pastEnabled:en.filter(function(x){return x.getAttribute('data-p55-iso')<tIso;}).length,
    todayEnabled:en.filter(function(x){return x.getAttribute('data-p55-iso')===tIso;}).length};
})()`);
const T = open.todayIso;
const D1 = isoAdd(T, 1), D2 = isoAdd(T, 8), D3 = isoAdd(T, 2), D4 = isoAdd(T, 12);
check("P55 弹层打开/语义/焦点", open.hidden === false && open.role === "dialog" && open.modal === "true" && open.triggerExpanded === "true" && open.bodyCls.indexOf("modal-open") >= 0 && open.activeId === "p55Close", open);
check("P55 标题/提示/预设", open.title === "日期范围" && open.presets.length === 4 && open.presets[0] === "今天" && open.presets[1] === "明天" && open.hint.indexOf("先点开始日期") >= 0, { title: open.title, presets: open.presets });
check("P55 月历周一优先 + 今日唯一标记", open.nDays >= 28 && open.dows.length === 7 && open.dows[0] === "周一" && open.dows[6] === "周日" && open.todayIso === T && open.todayCls.indexOf("today") >= 0 && open.todayEnabled === 1, { n: open.nDays, dows: open.dows, today: T });
check("P55 过去禁用/今天+未来可用/上一月禁用", (open.nDisabled >= 1 || open.todayIso.slice(8) === "01") && open.pastEnabled === 0 && open.prevDis === true && open.applyDis === true, { dis: open.nDisabled, pastEn: open.pastEnabled });
await c.shot("p12_audit/shots/p55_cdp_zh_open_1280.png");

await pickIso(D1);
const s1 = await calState();
const fD1 = fmtIso(D1, "zh");
check("P55 第一次点击设开始日，应用可用", s1.sel.length === 1 && s1.sel[0] === D1 && s1.applyDis === false && s1.preview.indexOf(fD1) >= 0, s1);
await pickIso(D2);
const s2 = await calState();
const expPreview = fD1 + " – " + fmtIso(D2, "zh");
const s2end = s2.preview === expPreview && s2.edgeEnd[0] === D2 && s2.sel.indexOf(D2) >= 0 && s2.applyDis === false && s2.rangeDays >= 1;
await c.ev(`document.getElementById('p55Prev').click(); true`); await sleep(220);
let s2back = await calState();
if (!(s2back.edgeStart[0] === D1 || s2back.sel.length)) { await c.ev(`document.getElementById('p55Next').click(); true`); await sleep(220); s2back = await calState(); }
const s2start = s2back.edgeStart[0] === D1 && s2back.rangeDays >= 1;
check("P55 第二次点设结束日 + 跨月区间/预览", s2end && s2start, { s2, s2back });
await c.shot("p12_audit/shots/p55_cdp_zh_selected_1280.png");
await c.ev(`document.getElementById('p55Apply').click(); true`);
await sleep(500);
const ap = await st();
check("P55 应用后关闭弹层 + 触发器显示范围", ap.ovHidden === true && ap.isSet === true && ap.clearHidden === false && ap.text === expPreview && ap.expanded === "false", ap);
check("P55 应用后 URL 写入 from/to/date", ap.url.indexOf("date=range") >= 0 && ap.url.indexOf("from=" + D1) >= 0 && ap.url.indexOf("to=" + D2) >= 0, ap.url);
check("P55 应用后筛选生效（count/summary）", /^共 \d+ 个活动/.test(ap.count) && ap.summary.indexOf(expPreview) >= 0, { count: ap.count, summary: ap.summary });
check("P55 应用后卡片数减少且 >0", ap.cards > 0 && ap.cards < fresh.cards, ap.cards);
await c.shot("p12_audit/shots/p55_cdp_zh_applied_1280.png");

await openPicker();
await c.ev(`document.querySelector('[data-p55-preset="tomorrow"]').click(); true`);
await sleep(450);
const tm = await st();
check("P55 明天预设立即应用", tm.text === fD1 && tm.ovHidden === true && tm.cards > 0 && tm.url.indexOf("from=" + D1) >= 0 && tm.url.indexOf("to=" + D1) >= 0, tm);

await openPicker();
await c.ev(`document.querySelector('[data-p55-preset="week"]').click(); true`);
await sleep(450);
const wk = await st();
const wFrom = T, wTo = isoAdd(T, 6);
const wText = fmtIso(wFrom, "zh") + " – " + fmtIso(wTo, "zh");
check("P55 未来 7 天预设", wk.text === wText && wk.cards > 0 && wk.clearHidden === false && wk.url.indexOf("from=" + wFrom) >= 0 && wk.url.indexOf("to=" + wTo) >= 0, wk);

await c.ev(`document.getElementById('clearRange').click(); true`);
await sleep(450);
const cl = await st();
check("P55 清除日期范围恢复全部", cl.text === "选择日期" && cl.cards === fresh.cards && cl.clearHidden === true && cl.url.indexOf("date=") < 0, cl);

await openPicker();
await pickIso(D1);
await pickIso(D1);
const sd = await calState();
check("P55 同一天点两次=单日范围", sd.sel.length === 1 && sd.sel[0] === D1 && sd.preview === fD1, sd);
await c.ev(`document.getElementById('p55Apply').click(); true`);
await sleep(400);
const sda = await st();
check("P55 单日应用/URL from=to", sda.text === fD1 && sda.url.indexOf("from=" + D1) >= 0 && sda.url.indexOf("to=" + D1) >= 0 && sda.cards > 0, { cards: sda.cards, url: sda.url });

await c.ev(`document.getElementById('clearRange').click(); true`); await sleep(350);
await openPicker();
await pickIso(D4);
await pickIso(D3);
const swap = await calState();
const swapTxt = fmtIso(D3, "zh") + " – " + fmtIso(D4, "zh");
await c.ev(`document.getElementById('p55Next').click(); true`); await sleep(220);
await c.ev(`document.getElementById('p55Prev').click(); true`); await sleep(220);
const swapEnd = await calState();
check("P55 先点晚再点早会自动交换", swap.preview === swapTxt && swap.edgeStart[0] === D3 && swapEnd.edgeEnd[0] === D4, { swap, swapEnd });
await c.ev(`document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); true`);
await sleep(300);
const esc = await st();
const focusId = await c.ev(`document.activeElement && document.activeElement.id`);
check("P55 Esc 关闭且不应用草稿 + 焦点回触发按钮", esc.ovHidden === true && esc.text === "选择日期" && esc.cards === fresh.cards && focusId === "p55DateBtn", { esc, focusId });

await load(`?lang=zh&date=range&from=${D1}&to=${D2}`, "light", [1280, 1000, false], 1000);
const deep = await st();
check("P55 直接深链恢复范围与计数", deep.text === expPreview && deep.clearHidden === false && deep.cards > 0 && deep.cards < fresh.cards && deep.summary.indexOf(expPreview) >= 0, deep);

await load(`?lang=de&date=range&from=${D1}&to=${D2}`, "light", [1280, 1000, false], 1000);
const de = await st();
const deText = fmtIso(D1, "de") + " – " + fmtIso(D2, "de");
check("P55 德语日期为 dd.mm.yyyy", de.text === deText && de.summary.indexOf(deText) >= 0, { text: de.text, summary: de.summary });
await openPicker();
const deOpen = await c.ev(`(function(){return {title:document.getElementById('p55Title').innerText,presets:[].map.call(document.querySelectorAll('.p55-preset'),function(x){return x.innerText.trim();}),month:document.querySelector('.p55-month').innerText,apply:document.getElementById('p55Apply').innerText};})()`);
await c.shot("p12_audit/shots/p55_cdp_de_open_1280.png");
await closePicker();
const deCjk = await c.ev(`(document.getElementById('main').innerText.match(/[\\u4e00-\\u9fff]/g)||[]).length`);
check("P55 德语弹层标签本地化", /Datum|Zeitraum/i.test(deOpen.title) && deOpen.apply === "Anwenden" && deOpen.presets[0] === "Heute" && /Dezember 2026|Januar 2027/.test(deOpen.month) && deCjk === 0, deOpen);

await load(`?lang=en&date=range&from=${D1}&to=${D2}`, "light", [1280, 1000, false], 1000);
const en = await st();
const enText = fmtIso(D1, "en") + " – " + fmtIso(D2, "en");
check("P55 英语日期为 mm/dd/yyyy", en.text === enText && en.summary.indexOf(enText) >= 0, { text: en.text, summary: en.summary });
await openPicker();
const enOpen = await c.ev(`(function(){return {title:document.getElementById('p55Title').innerText,apply:document.getElementById('p55Apply').innerText,month:document.querySelector('.p55-month').innerText};})()`);
await c.shot("p12_audit/shots/p55_cdp_en_open_1280.png");
await closePicker();
check("P55 英语弹层标签本地化", enOpen.apply === "Apply" && /December 2026|January 2027/.test(enOpen.month), enOpen);

if (T <= "2026-12-27") {
  await load("?lang=ja&date=range&from=2026-12-27&to=2027-01-03", "light", [1280, 1000, false], 1000);
  const ja = await st();
  check("P55 日语日期为年月日", ja.text === "2026年12月27日 – 2027年1月3日" && ja.summary.indexOf("2026年12月27日 – 2027年1月3日") >= 0, { text: ja.text });
  await openPicker();
  const jaOpen = await c.ev(`({title:document.getElementById('p55Title').innerText,apply:document.getElementById('p55Apply').innerText,month:document.querySelector('.p55-month').innerText})`);
  await c.shot("p12_audit/shots/p55_cdp_ja_open_1280.png");
  await closePicker();
  check("P55 日语弹层标签本地化", jaOpen.apply === "適用" && jaOpen.title === "日付範囲" && /2026年12月/.test(jaOpen.month), jaOpen);
} else {
  console.log("SKIP 日语日期格式（今日已超过固定样本日期）");
}

await load("?lang=zh", "light", [390, 844, true], 1000);
await openPicker();
const mob = await c.ev(`(function(){var ov=document.getElementById('p55Overlay'), d=ov.querySelector('.p55-dialog'); var r=d.getBoundingClientRect(); var days=[].slice.call(document.querySelectorAll('.p55-day')); var minW=Math.min.apply(null,days.map(function(x){return x.getBoundingClientRect().width;})); return {iw:innerWidth,docW:document.documentElement.scrollWidth,rect:{x:r.x,y:r.y,w:r.width,h:r.height},nDays:days.length,minW:minW,presets:document.querySelectorAll('.p55-preset').length};})()`);
await c.shot("p12_audit/shots/p55_cdp_zh_390_open.png");
check("P55 390 底部弹层铺满宽度且无横溢", mob.docW <= 391 && mob.rect.w >= 385 && mob.rect.w <= 391 && mob.nDays >= 28, mob);
check("P55 390 日期按钮最小 40px", mob.minW >= 40, { minW: mob.minW });
await c.ev(`document.querySelector('[data-p55-preset="tomorrow"]').click(); true`); await sleep(450);
const mobA = await st();
const mDocW = await c.ev(`document.documentElement.scrollWidth`);
check("P55 390 预设应用 + 无横溢", mobA.cards > 0 && mobA.ovHidden === true && mDocW <= 390, { cards: mobA.cards, docW: mDocW });
await c.shot("p12_audit/shots/p55_cdp_zh_390_applied.png");

await load(`?lang=zh&date=range&from=${D1}&to=${D2}`, "dark", [1280, 1000, false], 1000);
await openPicker();
const dark = await c.ev(`(function(){var d=document.querySelector('.p55-dialog'); var sd=getComputedStyle(d); var day=document.querySelector('.p55-day:not(:disabled)'); return {dark:matchMedia('(prefers-color-scheme: dark)').matches,bg:sd.backgroundColor,color:sd.color,month:getComputedStyle(document.querySelector('.p55-month')).color,dayColor:getComputedStyle(day).color};})()`);
await c.shot("p12_audit/shots/p55_cdp_zh_dark_1280.png");
const lum = (rgb) => { const p = (rgb.match(/\d+/g) || [255, 255, 255]).map(Number); return p[0] * 0.2126 + p[1] * 0.7152 + p[2] * 0.0722; };
check("P55 深色弹层为暗表面亮文字", dark.dark === true && lum(dark.bg) < 70 && lum(dark.color) > 140, dark);
await closePicker();

await load("?lang=zh", "light", [1280, 1000, false], 1000);
const errs = c.errs && c.errs.length ? c.errs.slice(-3) : [];
check("P55 无 JS 运行时错误", errs.length === 0, errs);
const passed = results.filter((r) => r.ok).length;
console.log(`P55 CDP: ${passed}/${results.length} 通过`);
fs.writeFileSync("p55_audit/cdp_p55_result.json", JSON.stringify({ passed, total: results.length, results }, null, 2));
c.ws.close();
process.exit(passed === results.length ? 0 : 1);
