// P36 · 开放时间全语种本地化 CDP 测试（卡片 + 弹窗；zh/en/de/ja/ar/ky/ru；深色 + 390）
import fs from "node:fs";
import { connect, sleep } from "../p32_audit/tools/cdp_lib.mjs";

const BASE = "http://127.0.0.1:8765/index.html";
const EV = JSON.parse(fs.readFileSync("site/data.json", "utf-8"));
const BY = new Map(EV.map((e) => [e.id, e]));
const MAP = JSON.parse(fs.readFileSync("data/opening_hours_i18n.json", "utf-8")).strings;
const E5 = "5a1645761fdaeae37e34"; // 用户截图的 event
const E034 = "03441c1979d6c521ed5a"; // P34 新采纳：标题 + 营业时间
const E034_CARD = "ad7126f46bb745bd53ae"; // 前端去重后保留的同 URL/同日同标题卡片（03441 被合并）
const OUT = "p12_audit/shots";
fs.mkdirSync(OUT, { recursive: true });

const c = await connect();
const results = [];
function check(name, ok, info) {
  results.push({ name, ok: !!ok });
  console.log((ok ? "PASS " : "FAIL ") + name + (info !== undefined ? " | " + info : ""));
}
const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();

async function poll(expr, tries = 120) {
  for (let i = 0; i < tries; i++) {
    try { if (await c.ev(expr)) return true; } catch {}
    await sleep(150);
  }
  return false;
}

async function openEvent(lang, id, theme = "light", viewport = [1280, 1000, false]) {
  await c.viewport(viewport[0], viewport[1], viewport[2]);
  await c.media(theme);
  await c.nav(`${BASE}?lang=${lang}&event=${id}&nostats=1&p36=${Date.now()}`);
  await sleep(700);
  await c.waitReady();
  const ok = await poll("(function(){var o=document.getElementById('evOverlay');return !!(o && !o.hidden && o.querySelector('.ev-row b'));})()");
  await sleep(350);
  return ok;
}

async function modalHours() {
  return norm(await c.ev("(document.querySelector('#evOverlay .ev-row b')||{}).innerText || ''"));
}
async function cardInfo(id) {
  return norm(await c.ev(`(function(){var c=document.querySelector('#list .card[data-id="${id}"]');return c ? (c.querySelector('.card-info')||{}).textContent||'' : '';})()`));
}
async function closeModal() {
  await c.ev("(document.getElementById('evClose')||{click:function(){}}).click(); true");
  await sleep(350);
}

// ---------- 1. zh modal (reported event) ----------
let ok = await openEvent("zh", E5, "light");
let h = await modalHours();
const zh5 = BY.get(E5).ohi.zh;
check("P36 zh 弹窗：用户截图事件 5a16 的时间行已译成中文", ok && h.includes(zh5) && !/Вт–Вс|Пн — выходной/.test(h), JSON.stringify({ ok, h }));
let modalHtml = norm(await c.ev("(document.querySelector('#evOverlay .ev-modal')||{}).innerText || ''"));
check("P36 zh 弹窗：标题/日期/时长保持中文，原文区与语言标注仍在", modalHtml.includes("市政厅新年展览") && modalHtml.includes("12月11日") && modalHtml.includes("俄语原文") && modalHtml.includes("机器翻译"), modalHtml.slice(0, 90));
await c.shot(`${OUT}/p36_zh_modal_1280.png`);
await closeModal();
let ci = await cardInfo(E5);
check("P36 zh 列表卡片：5a16 时间行已显示中文开放时间（无俄文星期）", ci.includes(zh5) && !/Вт–Вс|Пн — выходной/.test(ci), JSON.stringify(ci.slice(0, 160)));
await c.ev("(function(){var c=document.querySelector('#list .card[data-id=\"" + E5 + "\"]'); if(c) c.scrollIntoView({block:'center'}); return true;})()");
await sleep(500);
await c.shot(`${OUT}/p36_zh_card_1280.png`);

// ---------- 2. all current oh events (6 after P54 724 data / cross-day expiry), zh cards ----------
const ohEvents = EV.filter((e) => e.oh);
let cardOk = 0, cardBad = [];
for (const e of ohEvents) {
  const cid = e.id === E034 ? E034_CARD : e.id;
  const t = norm(await c.ev(`(function(){var c=document.querySelector('#list .card[data-id="${cid}"]'); return c ? c.querySelector('.card-info').textContent : '';})()`));
  if (t.includes(e.ohi.zh)) cardOk++; else cardBad.push(e.id);
}
check("P36 zh：6 个有开放时间的活动卡片全部显示各自中文译文（P54 724 数据）", ohEvents.length === 6 && cardOk === 6, JSON.stringify({ cardOk, bad: cardBad }));
check("P36 背景数据：6 个 oh 活动均含 76 语种 ohi", ohEvents.length === 6 && ohEvents.every((e) => Object.keys(e.ohi || {}).length === 76));

// ---------- 3. other languages (modal + card) ----------
const expect = {
  en: ["Tue–Sun 11:00–19:00", "Mon — closed"],
  de: ["Di–So 11:00–19:00", "Mo — Ruhetag"],
  ja: ["火～日 11:00～19:00", "月曜休み"],
  ar: ["الثلاثاء–الأحد 11:00–19:00", "الاثنين — يوم عطلة"],
  ky: ["Шейш–Жек 11:00–19:00", "Дүй — дем алыш"],
  ru: ["Вт–Вс 11:00–19:00", "Пн — выходной"],
};
for (const [lang, parts] of Object.entries(expect)) {
  const okL = await openEvent(lang, E5, "light");
  const mh = await modalHours();
  const goodModal = parts.every((x) => mh.includes(x));
  await closeModal();
  const cardT = await cardInfo(E5);
  const goodCard = parts.every((x) => cardT.includes(x));
  check(`P36 ${lang}：弹窗与卡片时间行已本地化`, okL && goodModal && goodCard, JSON.stringify({ modal: mh.slice(0, 90), card: cardT.slice(0, 110) }));
  if (lang === "de" || lang === "ar") await c.shot(`${OUT}/p36_${lang}_modal_1280.png`);
}

// ---------- 4. P34-approved 03441: opening hours separately translated ----------
let all034 = true, bad034 = [];
for (const lang of ["zh", "en", "de", "ja", "ar"]) {
  const ok2 = await openEvent(lang, E034_CARD, "light");
  const mh = await modalHours();
  const exp = BY.get(E034).ohi[lang];
  if (!ok2 || !mh.includes(exp)) { all034 = false; bad034.push([lang, mh]); }
  await closeModal();
}
check("P36 03441（P34 采纳）：zh/en/de/ja/ar 新营业时间均已本地化", all034, JSON.stringify(bad034));

// ---------- 5. 62ca manual override precedence ----------
ok = await openEvent("zh", "62ca52b139063891c48a", "light");
h = await modalHours();
const z62 = BY.get("62ca52b139063891c48a").ohi.zh;
check("P36 62ca：人工 override 仍优先（中文）", ok && h.includes(z62) && h.includes("周一闭馆"), h.slice(0, 120));
await closeModal();

// ---------- 6. dark mode ----------
ok = await openEvent("zh", E5, "dark");
h = await modalHours();
const darkInfo = await c.ev("(function(){var b=document.querySelector('#evOverlay .ev-row b'),m=document.querySelector('#evOverlay .ev-modal');return {b:b?getComputedStyle(b).color:'',m:m?getComputedStyle(m).backgroundColor:'',light:getComputedStyle(document.body).backgroundColor};})()");
check("P36 深色：5a16 弹窗中文开放时间可见、深色面板无亮块", ok && h.includes(zh5) && darkInfo.light === "rgb(15, 20, 28)" && darkInfo.m !== "rgb(255, 255, 255)", JSON.stringify({ h: h.slice(0, 80), darkInfo }));
await c.shot(`${OUT}/p36_zh_modal_dark_1280.png`);
await closeModal();

// ---------- 7. mobile 390 ----------
ok = await openEvent("zh", E5, "light", [390, 844, true]);
h = await modalHours();
const mob = await c.ev("({docW:document.documentElement.scrollWidth,iw:innerWidth,title:(document.getElementById('evTitle')||{}).innerText||''})");
check("P36 390：弹窗中文开放时间完整、无横向溢出", ok && h.includes(zh5) && mob.docW <= mob.iw + 1, JSON.stringify({ h: h.slice(0, 100), mob }));
await c.shot(`${OUT}/p36_zh_modal_390.png`);
await closeModal();

// ---------- 8. errors / baseline intact ----------
const base = await c.ev("({langs:(window.__p1Test&&window.__p1Test.langs||[]).length,cards:document.querySelectorAll('#list .card').length})");
check("P36 无 JS 运行时错误；76 语种 / 卡片为当前 upcoming 数（≥640）", c.errs.length === 0 && base.langs === 76 && base.cards >= 640 && base.cards <= 707, JSON.stringify({ errors: c.errs.slice(0, 3), base }));

const passed = results.filter((r) => r.ok).length;
fs.writeFileSync("p36_audit/cdp_p36_report.json", JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results, errors: c.errs.slice(0, 5) }, null, 2) + "\n");
console.log(`checks: ${passed}/${results.length}`);
if (passed !== results.length) process.exitCode = 1;
process.exit(passed === results.length ? 0 : 1);
