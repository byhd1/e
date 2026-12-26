# -*- coding: utf-8 -*-
import json, re, sys, io
from pathlib import Path
p = Path('src/template.html')
s = p.read_text(encoding='utf-8')
ui = json.loads(Path('data/p55_ui_i18n.json').read_text(encoding='utf-8'))
orig = s

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f'PATCH FAIL count={n} expected={count}: {old[:140]!r}')
    s = s.replace(old, new)

# 1) markup: range row
old_markup = '''      <div class="frow range-row">
        <span class="flabel" data-i18n="labelRange">Период</span>
        <input type="text" id="dateFrom" class="date-input" inputmode="numeric" maxlength="10" autocomplete="off" aria-label="С даты">
        <span class="range-sep">—</span>
        <input type="text" id="dateTo" class="date-input" inputmode="numeric" maxlength="10" autocomplete="off" aria-label="По дату">
        <button type="button" class="mini-btn" id="applyRange">OK</button>
        <button type="button" class="mini-btn ghost" id="clearRange" aria-label="Очистить период" title="Очистить период">✕</button>
      </div>'''
new_markup = '''      <div class="frow range-row">
        <span class="flabel" data-i18n="labelRange">Период</span>
        <div class="p55-pick-wrap">
          <button type="button" class="p55-trigger" id="p55DateBtn" aria-haspopup="dialog" aria-controls="p55Overlay" aria-expanded="false" aria-label="Период">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 3v4M16 3v4M3 10h18"/></svg>
            <span class="p55-trigger-text" id="p55RangeVal">Выбрать даты</span>
            <svg class="p55-chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>
          </button>
          <button type="button" class="p55-clear-x" id="clearRange" aria-label="Очистить период" title="Очистить период" hidden>✕</button>
        </div>
      </div>'''
rep(old_markup, new_markup)

# 2) modal markup after evOverlay
old_modal_anchor = '''<div id="evOverlay" class="ev-overlay" hidden>
  <div class="ev-modal" role="dialog" aria-modal="true" aria-labelledby="evTitle" aria-label="О событии" tabindex="-1"></div>
</div>
'''
new_modal_anchor = old_modal_anchor + '''
<div id="p55Overlay" class="p55-overlay" hidden>
  <div class="p55-dialog" role="dialog" aria-modal="true" aria-labelledby="p55Title" tabindex="-1">
    <div class="p55-head">
      <h2 id="p55Title" class="p55-title" data-i18n="labelRange">Период</h2>
      <button type="button" class="p55-close" id="p55Close" aria-label="Закрыть">✕</button>
    </div>
    <p class="p55-hint" id="p55Hint" data-i18n="p55Hint">Сначала нажмите дату начала, затем дату окончания. Дважды нажмите одну дату, чтобы оставить только этот день.</p>
    <div class="p55-presets" id="p55Presets">
      <button type="button" class="p55-preset" data-p55-preset="today" data-i18n="today">Сегодня</button>
      <button type="button" class="p55-preset" data-p55-preset="tomorrow" data-i18n="tomorrow">Завтра</button>
      <button type="button" class="p55-preset" data-p55-preset="week" data-i18n="week">7 дней</button>
      <button type="button" class="p55-preset" data-p55-preset="month" data-i18n="month">30 дней</button>
    </div>
    <div class="p55-cal" id="p55Cal"></div>
    <div class="p55-foot">
      <div class="p55-preview" id="p55Preview" aria-live="polite"></div>
      <div class="p55-actions">
        <button type="button" class="p55-btn-clear" id="p55Clear" data-i18n="clearRange">Сбросить</button>
        <button type="button" class="p55-btn-apply" id="p55Apply" data-i18n="p55Apply" disabled>Применить</button>
      </div>
    </div>
  </div>
</div>
'''
rep(old_modal_anchor, new_modal_anchor)

# 3) P55_UI block after P44_UI_END
anchor = '  /* P44_UI_END */\n'
if s.count(anchor) != 1: raise SystemExit('P44_UI_END anchor count '+str(s.count(anchor)))
ui_json = json.dumps(ui, ensure_ascii=False, separators=(',', ':'))
p55_block = anchor + '''
  /* P55_UI_START */
  var P55_UI = ''' + ui_json + ''';
  Object.keys(DATA).forEach(function(code){
    var p55src = P55_UI[code] || P55_UI.en || {};
    for(var p55k in p55src){ if(!DATA[code][p55k]) DATA[code][p55k] = p55src[p55k]; }
  });
  /* P55_UI_END */
'''
s = s.replace(anchor, p55_block)

# 4) CSS before final </style>
css = r'''
  /* ================= P55 日期范围选择器 ================= */
  .p55-pick-wrap{display:flex;align-items:center;gap:6px;flex:1 1 260px;min-width:0;flex-wrap:wrap}
  .p55-trigger{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 13px;border:1px solid var(--line);border-radius:10px;background:var(--surface);color:var(--ink-2);font:600 13px/1.2 inherit;font-family:inherit;cursor:pointer;min-width:190px;max-width:100%;text-align:start;transition:border-color .15s,background .15s}
  .p55-trigger svg{flex:0 0 auto;width:16px;height:16px}
  .p55-trigger:hover{border-color:var(--blue-line);color:var(--blue-strong);background:var(--blue-soft)}
  .p55-trigger.is-set{border-color:var(--blue-line);color:var(--blue-strong);background:var(--blue-soft)}
  .p55-trigger .p55-chev{width:13px;height:13px;opacity:.65}
  .p55-trigger-text{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .p55-clear-x{width:44px;height:44px;flex:0 0 auto;border:1px solid var(--line);border-radius:10px;background:var(--surface);color:var(--muted);cursor:pointer;font-family:inherit;font-size:14px;display:inline-flex;align-items:center;justify-content:center}
  .p55-clear-x:hover{border-color:var(--line-strong);color:var(--ink)}
  .p55-overlay{position:fixed;inset:0;z-index:90;background:rgba(7,13,28,.56);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);display:flex;align-items:center;justify-content:center;padding:22px;animation:evFade .16s ease both}
  .p55-overlay[hidden]{display:none!important}
  .p55-dialog{width:min(448px,100%);max-height:88vh;overflow:auto;-webkit-overflow-scrolling:touch;background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:22px;box-shadow:0 30px 90px -24px rgba(2,8,26,.6);padding:22px 24px 20px;outline:none;animation:evPop .2s cubic-bezier(.2,.8,.3,1) both}
  .p55-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin-bottom:6px}
  .p55-title{font-size:21px;font-weight:800;line-height:1.2;margin:0;letter-spacing:-.01em}
  .p55-close{width:34px;height:34px;border-radius:50%;border:1px solid var(--line);background:var(--surface-2);color:var(--muted);font-size:15px;cursor:pointer;flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center}
  .p55-close:hover{color:var(--ink);border-color:var(--line-strong)}
  .p55-hint{font-size:12.5px;line-height:1.55;color:var(--muted);margin:0 0 12px}
  .p55-presets{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}
  .p55-preset{min-height:36px;border:1px solid var(--line);border-radius:999px;background:var(--surface);color:var(--ink-2);padding:0 12px;font:600 12px/1.2 inherit;font-family:inherit;cursor:pointer}
  .p55-preset:hover{border-color:var(--blue-line);background:var(--blue-soft);color:var(--blue-strong)}
  .p55-cal{border:1px solid var(--line);border-radius:14px;padding:10px 10px 12px;background:var(--surface-2)}
  .p55-cal-head{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px}
  .p55-month{font-size:14px;font-weight:800;color:var(--ink);letter-spacing:.01em}
  .p55-nav{width:36px;height:36px;border-radius:10px;border:1px solid transparent;background:transparent;color:var(--ink-2);font-family:inherit;font-size:20px;line-height:1;cursor:pointer;display:inline-flex;align-items:center;justify-content:center}
  .p55-nav:hover:not(:disabled){background:var(--surface);border-color:var(--line);color:var(--blue-strong)}
  .p55-nav:disabled{opacity:.28;cursor:default}
  .p55-grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:2px 0;text-align:center}
  .p55-dow{font-size:10.5px;font-weight:700;color:var(--faint);text-transform:uppercase;letter-spacing:.02em;padding:4px 0 6px}
  .p55-blank{height:40px}
  .p55-day{position:relative;height:40px;width:100%;border:0;border-radius:10px;background:transparent;color:var(--ink-2);font:600 13px/1 inherit;font-family:inherit;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;font-variant-numeric:tabular-nums}
  .p55-day:hover:not(:disabled){background:var(--blue-soft);color:var(--blue-strong)}
  .p55-day:disabled{opacity:.26;cursor:default}
  .p55-day.today:not(.sel):not(.in-range){box-shadow:inset 0 0 0 1px var(--blue-line);color:var(--blue-strong)}
  .p55-day.in-range{background:var(--blue-soft);color:var(--blue-strong);border-radius:0}
  .p55-day.in-range.edge-start{border-radius:10px 0 0 10px}
  .p55-day.in-range.edge-end{border-radius:0 10px 10px 0}
  .p55-day.sel{background:var(--blue);color:#fff;font-weight:800;border-radius:10px}
  .p55-day.sel:hover{background:var(--blue);color:#fff}
  .p55-day.sel.today{box-shadow:none}
  .p55-foot{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-top:13px}
  .p55-preview{font-size:12.5px;font-weight:700;color:var(--muted);min-height:20px;line-height:1.4;flex:1 1 140px}
  .p55-preview.ready{color:var(--blue-strong)}
  .p55-actions{display:flex;gap:7px;margin-inline-start:auto}
  .p55-btn-clear{min-height:42px;border:1px solid var(--line);border-radius:10px;background:var(--surface);color:var(--muted);padding:0 13px;font:700 12.5px/1.2 inherit;font-family:inherit;cursor:pointer}
  .p55-btn-clear:hover{color:var(--ink);border-color:var(--line-strong)}
  .p55-btn-apply{min-height:42px;border:0;border-radius:10px;background:var(--blue);color:#fff;padding:0 18px;font:800 12.5px/1.2 inherit;font-family:inherit;cursor:pointer;box-shadow:0 8px 18px -10px rgba(76,99,210,.7)}
  .p55-btn-apply:disabled{opacity:.4;cursor:default;box-shadow:none}
  .p55-btn-apply:hover:not(:disabled){filter:brightness(1.08)}
  @media (max-width:720px){
    .p55-pick-wrap{flex:1 1 100%}
    .p55-trigger{flex:1 1 auto;min-width:0}
    .p55-overlay{align-items:flex-end;padding:0}
    .p55-dialog{width:100%;max-height:92vh;border-radius:20px 20px 0 0;padding:20px 18px calc(18px + env(safe-area-inset-bottom))}
    .p55-close{width:40px;height:40px}
    .p55-preset{min-height:40px}
    .p55-nav{width:40px;height:40px}
    .p55-day,.p55-blank{height:44px}
    .p55-day{font-size:14px}
    .p55-dow{font-size:11px;padding:4px 0 4px}
    .p55-foot{gap:8px}
    .p55-btn-clear,.p55-btn-apply{min-height:44px}
  }
'''
idx = s.rfind('</style>')
if idx < 0: raise SystemExit('no style close')
s = s[:idx] + css + '\n' + s[idx:]

# 5) replace old date range JS block
start = s.index('  function normDateInput(v){')
end_marker = '  function scrollToListTop(){'
end = s.index(end_marker, start)
new_js = r'''  // ================= P55 日期范围选择器 =================
  var P55_YMD = "zh fa ko lt mn kl hu se sv eu ky ja si dv".split(" ");
  var P55_MDY = ["en", "fil"];
  var P55_ST = { open:false, y:0, m:0, from:"", to:"", lastFocus:null };
  function p55Pad2(n){ return n < 10 ? "0" + n : "" + n; }
  function p55IsoVal(y, m, d){ return y + "-" + p55Pad2(m + 1) + "-" + p55Pad2(d); }
  function p55Fmt(iso){
    if(!iso) return "";
    var pp = String(iso).split("-");
    if(pp.length !== 3) return iso;
    var y = +pp[0], m = +pp[1], d = +pp[2];
    if(LANG === "zh" || LANG === "ja") return y + "年" + m + "月" + d + "日";
    if(LANG === "ko") return y + "년 " + m + "월 " + d + "일";
    if(P55_MDY.indexOf(LANG) >= 0) return p55Pad2(m) + "/" + p55Pad2(d) + "/" + y;
    if(P55_YMD.indexOf(LANG) >= 0) return y + "-" + p55Pad2(m) + "-" + p55Pad2(d);
    return p55Pad2(d) + "." + p55Pad2(m) + "." + y;
  }
  function p55MonthName(y, m){
    if(LANG === "zh" || LANG === "ja") return y + "年" + (m + 1) + "月";
    if(LANG === "ko") return y + "년 " + (m + 1) + "월";
    var names = (DATA[LANG] && DATA[LANG].months) || [];
    return (names[m] || (m + 1)) + " " + y;
  }
  function p55MaxIso(){
    var mx = TODAY_ISO;
    try{ EV.forEach(function(e){ if(e && e._end && e._end > mx) mx = e._end; }); }catch(e){}
    return mx;
  }
  function p55Weekdays(){
    var w = (DATA[LANG] && DATA[LANG].weekdays && DATA[LANG].weekdays.length === 7) ? DATA[LANG].weekdays : ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"];
    var out = [];
    for(var i=1; i<7; i++) out.push(w[i]);
    out.push(w[0]);
    return out;
  }
  function p55RangeText(){
    if(!state.from && !state.to) return "";
    if(state.from && state.to && state.from === state.to) return p55Fmt(state.from);
    return (state.from ? p55Fmt(state.from) : "…") + " – " + (state.to ? p55Fmt(state.to) : "…");
  }
  function p55SyncTrigger(){
    var btn = document.getElementById("p55DateBtn"), val = document.getElementById("p55RangeVal");
    if(!btn || !val) return;
    var txt = p55RangeText(), has = !!(state.from || state.to);
    val.textContent = has ? txt : t("p55Pick");
    btn.setAttribute("aria-label", (has ? t("labelRange") + ": " + txt : t("labelRange") + " — " + t("p55Pick")));
    btn.classList.toggle("is-set", has);
    var cr = document.getElementById("clearRange");
    if(cr){ cr.hidden = !has; cr.title = t("clearRange"); cr.setAttribute("aria-label", t("clearRange")); }
  }
  function p55Preview(){
    var pv = document.getElementById("p55Preview"), ap = document.getElementById("p55Apply");
    if(!pv || !ap) return;
    var f = P55_ST.from, tt = P55_ST.to;
    if(!f){ pv.textContent = t("p55Pick"); pv.classList.remove("ready"); ap.disabled = true; return; }
    if(tt){ pv.textContent = (tt === f) ? p55Fmt(f) : (p55Fmt(f) + " – " + p55Fmt(tt)); }
    else { pv.textContent = t("p55Start") + ": " + p55Fmt(f); }
    pv.classList.add("ready"); ap.disabled = false;
  }
  function p55RenderCal(){
    var cal = document.getElementById("p55Cal"); if(!cal) return;
    var minIso = TODAY_ISO, maxIso = p55MaxIso();
    var minY = +minIso.slice(0,4), minM = +minIso.slice(5,7) - 1;
    var maxY = +maxIso.slice(0,4), maxM = +maxIso.slice(5,7) - 1;
    if(P55_ST.y < minY || (P55_ST.y === minY && P55_ST.m < minM)){ P55_ST.y = minY; P55_ST.m = minM; }
    if(P55_ST.y > maxY || (P55_ST.y === maxY && P55_ST.m > maxM)){ P55_ST.y = maxY; P55_ST.m = maxM; }
    var y = P55_ST.y, m = P55_ST.m;
    var prevDis = (y === minY && m === minM), nextDis = (y === maxY && m === maxM);
    var wd = p55Weekdays();
    var off = (new Date(y, m, 1).getDay() + 6) % 7;
    var dim = new Date(y, m + 1, 0).getDate();
    var h = '<div class="p55-cal-head">'
      + '<button type="button" class="p55-nav" id="p55Prev" data-p55-nav="-1" aria-label="' + esc(t("p55Prev")) + '"' + (prevDis ? ' disabled' : '') + '>‹</button>'
      + '<div class="p55-month" aria-live="polite">' + esc(p55MonthName(y, m)) + '</div>'
      + '<button type="button" class="p55-nav" id="p55Next" data-p55-nav="1" aria-label="' + esc(t("p55Next")) + '"' + (nextDis ? ' disabled' : '') + '>›</button>'
      + '</div><div class="p55-grid" role="group" aria-label="' + esc(p55MonthName(y, m)) + '">';
    wd.forEach(function(x){ h += '<span class="p55-dow" aria-hidden="true">' + esc(x) + '</span>'; });
    for(var k=0; k<off; k++) h += '<span class="p55-blank" aria-hidden="true"></span>';
    for(var d=1; d<=dim; d++){
      var iso = p55IsoVal(y, m, d);
      var dis = iso < minIso || iso > maxIso;
      var cls = "p55-day";
      if(iso === TODAY_ISO) cls += " today";
      if(P55_ST.from && P55_ST.to && iso >= P55_ST.from && iso <= P55_ST.to) cls += " in-range";
      if(P55_ST.from && iso === P55_ST.from) cls += " edge-start";
      if(P55_ST.to && iso === P55_ST.to) cls += " edge-end";
      if(iso === P55_ST.from || iso === P55_ST.to) cls += " sel";
      h += '<button type="button" class="' + cls + '" data-p55-iso="' + iso + '" aria-label="' + esc(p55Fmt(iso) + " · " + fmtWeekday(iso)) + '"' + (dis ? ' disabled' : '') + ' aria-pressed="' + ((iso === P55_ST.from || iso === P55_ST.to) ? "true" : "false") + '">' + d + '</button>';
    }
    var total = off + dim, tail = (7 - (total % 7)) % 7;
    for(var j=0; j<tail; j++) h += '<span class="p55-blank" aria-hidden="true"></span>';
    h += '</div>';
    cal.innerHTML = h;
    p55Preview();
  }
  function p55Open(){
    var ov = document.getElementById("p55Overlay"); if(!ov) return;
    P55_ST.lastFocus = document.activeElement;
    P55_ST.from = state.from || ""; P55_ST.to = state.to || "";
    var base = P55_ST.from || TODAY_ISO, bp = base.split("-");
    P55_ST.y = +bp[0]; P55_ST.m = +bp[1] - 1;
    P55_ST.open = true; ov.hidden = false;
    document.body.classList.add("modal-open");
    var btn = document.getElementById("p55DateBtn"); if(btn) btn.setAttribute("aria-expanded", "true");
    p55RenderCal();
    try{ var c = document.getElementById("p55Close"); if(c) c.focus(); }catch(e){}
  }
  function p55Hide(){
    var ov = document.getElementById("p55Overlay"); if(ov) ov.hidden = true;
    document.body.classList.remove("modal-open");
    P55_ST.open = false;
    var btn = document.getElementById("p55DateBtn"); if(btn) btn.setAttribute("aria-expanded", "false");
  }
  function p55Close(restore){
    if(!P55_ST.open) return;
    var back = P55_ST.lastFocus;
    p55Hide();
    if(restore && back && back.focus){ try{ back.focus(); }catch(e){} }
    P55_ST.lastFocus = null;
  }
  function p55PickDay(iso){
    if(!iso) return;
    if(!P55_ST.from || (P55_ST.from && P55_ST.to)){ P55_ST.from = iso; P55_ST.to = ""; }
    else if(iso < P55_ST.from){ P55_ST.to = P55_ST.from; P55_ST.from = iso; }
    else { P55_ST.to = iso; }
    p55RenderCal();
  }
  function p55ApplyDraft(){
    if(!P55_ST.from) return;
    state.from = P55_ST.from; state.to = P55_ST.to || P55_ST.from; state.date = "range";
    var back = P55_ST.lastFocus;
    p55Hide(); P55_ST.lastFocus = null;
    renderAll();
    try{ if(back && back.focus) back.focus(); }catch(e){}
  }
  function p55ClearRange(restoreFocus){
    state.from = state.to = ""; state.date = "upcoming";
    P55_ST.from = P55_ST.to = "";
    p55Close(!!restoreFocus);
    renderAll();
  }
  function p55Preset(k){
    var f = TODAY_ISO, tt = TODAY_ISO;
    if(k === "tomorrow"){ f = tt = TOMORROW_ISO; }
    else if(k === "week"){ tt = IN7_ISO; }
    else if(k === "month"){ tt = IN30_ISO; }
    P55_ST.from = f; P55_ST.to = tt;
    p55ApplyDraft();
  }
  function p55OnRenderAll(){
    p55SyncTrigger();
    if(P55_ST.open) p55RenderCal();
  }
  (function bindP55Controls(){
    var btn = document.getElementById("p55DateBtn");
    if(btn) btn.addEventListener("click", p55Open);
    var cr = document.getElementById("clearRange");
    if(cr) cr.addEventListener("click", function(){ p55ClearRange(false); });
    var ov = document.getElementById("p55Overlay");
    if(ov){
      ov.addEventListener("click", function(ev){
        if(ev.target === ov){ p55Close(true); return; }
        var el = ev.target.closest ? ev.target.closest("[data-p55-nav],[data-p55-iso],[data-p55-preset]") : null;
        if(!el) return;
        if(el.hasAttribute("data-p55-nav")){
          var delta = +el.getAttribute("data-p55-nav");
          var dd = new Date(P55_ST.y, P55_ST.m + delta, 1);
          P55_ST.y = dd.getFullYear(); P55_ST.m = dd.getMonth(); p55RenderCal(); return;
        }
        if(el.hasAttribute("data-p55-iso")){ p55PickDay(el.getAttribute("data-p55-iso")); return; }
        if(el.hasAttribute("data-p55-preset")){ p55Preset(el.getAttribute("data-p55-preset")); return; }
      });
    }
    var cl = document.getElementById("p55Close"); if(cl) cl.addEventListener("click", function(){ p55Close(true); });
    var ap = document.getElementById("p55Apply"); if(ap) ap.addEventListener("click", p55ApplyDraft);
    var pc = document.getElementById("p55Clear"); if(pc) pc.addEventListener("click", function(){ p55ClearRange(true); });
    document.addEventListener("keydown", function(ev){ if(ev.key === "Escape" && P55_ST.open){ ev.preventDefault(); p55Close(true); } });
  })();
'''
s = s[:start] + new_js + s[end:]

# 6) renderDateChips: remove old input references
old = '''      state.date = k;
      state.from = state.to = "";
      var f = document.getElementById("dateFrom"), t2 = document.getElementById("dateTo");
      if(f) f.value = ""; if(t2) t2.value = "";
      renderAll();'''
new = '''      state.date = k;
      state.from = state.to = "";
      renderAll();'''
rep(old, new)

# 7) clearAllFilters: drop old inputs
old = '''    var cb = document.getElementById("clearBtn"); if(cb) cb.classList.remove("show");
    var df = document.getElementById("dateFrom"), dt = document.getElementById("dateTo");
    if(df) df.value = ""; if(dt) dt.value = "";
    renderAll();'''
new = '''    var cb = document.getElementById("clearBtn"); if(cb) cb.classList.remove("show");
    renderAll();'''
rep(old, new)

# 8) applyStatic: drop placeholder old inputs; add close label/sync
old = '''    var _df = document.getElementById("dateFrom"), _dt = document.getElementById("dateTo");
    if(_df) _df.placeholder = t("datePh");
    if(_dt) _dt.placeholder = t("datePh");
'''
rep(old, '')
old = '''    var _cr = document.getElementById("clearRange"); if(_cr) _cr.setAttribute("aria-label", t("clearRange"));
    var _lp = document.getElementById("langPanel");'''
new = '''    var _cr = document.getElementById("clearRange"); if(_cr) _cr.setAttribute("aria-label", t("clearRange"));
    var _p55x = document.getElementById("p55Close"); if(_p55x) _p55x.setAttribute("aria-label", t("close"));
    p55SyncTrigger();
    var _lp = document.getElementById("langPanel");'''
rep(old, new)

# 9) renderAll hook
old = '''    renderFilterToggle();
    renderAudit();
    syncURL();'''
new = '''    renderFilterToggle();
    renderAudit();
    p55OnRenderAll();
    syncURL();'''
rep(old, new)

# 10) filter summary local dates
old = '''        if(state.from || state.to) parts.push((state.from || "…") + " – " + (state.to || "…"));'''
new = '''        if(state.from || state.to) parts.push((state.from ? p55Fmt(state.from) : "…") + " – " + (state.to ? p55Fmt(state.to) : "…"));'''
rep(old, new)

p.write_text(s, encoding='utf-8')
print('template patched bytes', len(orig), '->', len(s))
