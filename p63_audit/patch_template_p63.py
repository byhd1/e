"""P63 redesign: compact hero, onboarding guide, calmer cards, explicit dates.

Idempotent-ish: asserts each anchor appears exactly once before patching.
Run from the repo root: python p63_audit/patch_template_p63.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "src" / "template.html"
s = T.read_text(encoding="utf-8")
orig = s


def once(old, new, label):
    global s
    n = s.count(old)
    assert n == 1, f"{label}: expected 1 occurrence, got {n}"
    s = s.replace(old, new, 1)


# ---------------------------------------------------------------- 1. guide HTML
GUIDE = '''    <div class="p63-guide" id="p63Guide" role="note">
      <span class="p63-guide-title"><span aria-hidden="true">💡</span> <span data-i18n="p63GuideTitle">How to use</span></span>
      <span class="p63-guide-steps">
        <span class="p63-guide-step"><b aria-hidden="true">1</b><span data-i18n="p63Guide1">Pick a date</span></span>
        <span class="p63-guide-arrow" aria-hidden="true">→</span>
        <span class="p63-guide-step"><b aria-hidden="true">2</b><span data-i18n="p63Guide2">Choose an event</span></span>
        <span class="p63-guide-arrow" aria-hidden="true">→</span>
        <span class="p63-guide-step"><b aria-hidden="true">3</b><span data-i18n="p63Guide3">Open the card for details</span></span>
      </span>
    </div>
'''
once('''      <button class="clear" id="clearBtn" type="button" title="Очистить" aria-label="Очистить">✕</button>
    </div>
    <div class="tabs" id="tabs" role="tablist">
''', '''      <button class="clear" id="clearBtn" type="button" title="Очистить" aria-label="Очистить">✕</button>
    </div>
''' + GUIDE + '''    <div class="tabs" id="tabs" role="tablist">
''', "guide")

# ---------------------------------------------------------------- 2. P63_UI block
ui = json.loads((ROOT / "data" / "p63_ui_i18n.json").read_text(encoding="utf-8"))
P63BLOCK = ('  /* P63_UI_START */\n'
            '  var P63_UI = ' + json.dumps(ui, ensure_ascii=False, separators=(",", ":")) + ';\n'
            '  Object.keys(DATA).forEach(function(code){\n'
            '    var p63src = P63_UI[code] || P63_UI.en || {};\n'
            '    for(var p63k in p63src){ if(!DATA[code][p63k]) DATA[code][p63k] = p63src[p63k]; }\n'
            '  });\n'
            '  /* P63_UI_END */\n\n')
once('  /* P55_UI_END */\n\n', '  /* P55_UI_END */\n' + P63BLOCK, "P63_UI")

# ---------------------------------------------------------------- 3. card date row
once('''    var timeTxt = e.tm ? e.tm : (e.d!==e._end ? t("multiDay") : t("tbd"));
    if(e.sd && e.sd!==e.d){
      try{
        timeTxt = DATA[LANG].fmtDate(parseDate(e.sd)) + " – " + DATA[LANG].fmtDate(parseDate(e.d)) + " · " + t("multiDay");
      }catch(err){ timeTxt = e.sd + " – " + e.d; }
    }
    var ohTxt = (typeof eventHours === "function") ? eventHours(e) : "";
    if(ohTxt){
      if(e.sd && e.sd!==e.d) timeTxt += " · " + ohTxt;
      else timeTxt = ohTxt;
    }
''', '''    var timeTxt = e.tm ? e.tm : (e.d!==e._end ? t("multiDay") : t("tbd"));
    if(e.sd && e.sd!==e.d){
      try{
        timeTxt = DATA[LANG].fmtDate(parseDate(e.sd)) + " – " + DATA[LANG].fmtDate(parseDate(e.d)) + " · " + t("multiDay");
      }catch(err){ timeTxt = e.sd + " – " + e.d; }
    }
    var ohTxt = (typeof eventHours === "function") ? eventHours(e) : "";
    if(ohTxt){
      if(e.sd && e.sd!==e.d) timeTxt += " · " + ohTxt;
      else timeTxt = ohTxt;
    }
    // P63: explicit event date at the top of every card; for ranges the date badge shows
    // "start – end" while the info row keeps only the time / all-day note.
    var p63When = "";
    try{
      var p63s = e.sd || e.d, p63e = e.d || p63s;
      if(p63s){
        var p63txt = (p63e && p63e !== p63s)
          ? (fmtDate(p63s) + " – " + fmtDate(p63e))
          : (fmtDate(p63s) + " · " + fmtWeekday(p63s));
        p63When = '<div class="p63-when" title="' + esc(t("labelTime")) + '"><span>' + esc(p63txt) + '</span>'
          + ((p63e && p63e !== p63s) ? '<span class="p63-when-tag">' + esc(t("multiDayGroup")) + '</span>' : '')
          + '</div>';
      }
    }catch(err){ p63When = ""; }
    var p63TimeTxt = timeTxt;
    if(e.sd && e.sd !== e.d){ p63TimeTxt = ohTxt || e.tm || t("multiDay"); }
''', "p63-when vars")

once('''    return '<article class="card' + (whenState === "ended" ? " is-past" : "") + '" data-id="'+esc(e.id)+'" data-when="'+whenState+'">'
      + '<a class="card-title" href="'+esc(evHref)+'" data-eid="'+esc(e.id)+'">'+esc(ttl)+"</a>"
''', '''    return '<article class="card' + (whenState === "ended" ? " is-past" : "") + '" data-id="'+esc(e.id)+'" data-when="'+whenState+'">'
      + p63When
      + '<a class="card-title" href="'+esc(evHref)+'" data-eid="'+esc(e.id)+'">'+esc(ttl)+"</a>"
''', "p63-when insert")

once('''      +   '<span><span class="ico ico-clock" aria-hidden="true"></span>'+esc(timeTxt)+"</span>"
''', '''      +   '<span><span class="ico ico-clock" aria-hidden="true"></span>'+esc(p63TimeTxt)+"</span>"
''', "p63-time use")

# ---------------------------------------------------------------- 4. multi-day note
once('''<span class="de-title">' + esc(t("multiDayGroup")) + '</span><span class="de-meta">' + esc(t("multiDay")) + '</span></span>'
''', '''<span class="de-title">' + esc(t("multiDayGroup")) + '</span><span class="de-meta p63-multi-note">' + esc(t("p63MultiNote")) + '</span></span>'
''', "multi note")

# ---------------------------------------------------------------- 5. CSS
CSS = '''<style id="p63">
/* ================= P63 (2026-12-31): calmer home page + explicit dates ================= */
.hero{padding:0 0 50px !important}
.hero-inner{display:block !important;padding-top:22px !important;padding-bottom:0 !important}
.hero-art,.hero-stats,.hero-quote{display:none !important}
.hero-copy{max-width:940px !important}
.hero h1{font-size:34px !important;line-height:1.15 !important;margin:0 0 8px !important;max-width:none !important}
.hero .sub{margin:0 !important;max-width:none !important;font-size:13px !important;line-height:1.55 !important}
.controls{margin-top:-27px !important}
/* short onboarding strip, directly below search */
.p63-guide{display:flex;align-items:center;flex-wrap:wrap;gap:6px 12px;margin:10px 0 0;padding:9px 13px;
  border:1px solid #dbe4fa;border-radius:12px;background:linear-gradient(135deg,#f7f9ff,#eef4ff);
  font-size:12.5px;line-height:1.35;color:#33415a}
.p63-guide-title{display:inline-flex;align-items:center;gap:5px;font-weight:750;color:#233b8e;white-space:nowrap}
.p63-guide-steps{display:flex;align-items:center;flex-wrap:wrap;gap:4px 8px;min-width:0}
.p63-guide-step{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.p63-guide-step b{display:inline-flex;width:17px;height:17px;border-radius:50%;background:#4c63d2;color:#fff;
  font-size:10.5px;font-weight:700;align-items:center;justify-content:center;flex:0 0 auto}
.p63-guide-arrow{color:#9aa7c7;font-size:12px}
html[dir="rtl"] .p63-guide-arrow{display:inline-block;transform:scaleX(-1)}
/* tabs: light underline navigation instead of heavy pills */
.tabs{display:flex !important;flex-wrap:nowrap !important;gap:2px !important;margin:10px 0 0 !important;
  border-bottom:1px solid var(--line);overflow-x:auto;scrollbar-width:none;padding:0 !important}
.tabs::-webkit-scrollbar{display:none}
.tab{flex:0 0 auto !important;border:0 !important;border-radius:8px 8px 0 0 !important;background:transparent !important;
  padding:9px 13px !important;font-size:14px !important;font-weight:650 !important;color:var(--muted) !important;
  white-space:nowrap !important;box-shadow:none !important;position:relative;line-height:1.2 !important;
  overflow:visible !important;text-overflow:clip !important;min-height:38px}
.tab:hover{color:var(--accent-2) !important;background:var(--blue-soft) !important}
.tab.on{color:var(--accent-2) !important;background:transparent !important}
.tab.on::after{content:"";position:absolute;left:12px;right:12px;bottom:-1px;height:2px;background:var(--accent);border-radius:2px}
/* quick picks: slimmer, with a visible localized label */
#quickChips{margin-top:10px !important;gap:6px !important;align-items:center}
#quickChips::before{content:attr(aria-label);font-size:11.5px;font-weight:650;color:var(--muted);margin-inline-end:2px;white-space:nowrap}
#quickChips .qchip{min-height:34px !important;padding:5px 11px !important;font-size:12.5px !important;
  border-color:var(--line) !important;box-shadow:none !important;background:var(--surface) !important}
#quickChips .qchip.on{background:var(--blue-soft) !important;border-color:var(--blue-line) !important;color:var(--blue-strong) !important}
/* travel tools: collapsed one-line disclosure on all screens */
#svcBox{margin-top:10px !important;padding:1px 14px !important;border:1px solid var(--line) !important;
  border-radius:12px !important;background:var(--surface) !important;box-shadow:none !important}
#svcBox .svc-head{display:flex !important;align-items:center;justify-content:space-between;gap:10px;padding:8px 0 !important}
#svcBox .trip-links-sub,#svcBox .trip-links-kicker{display:none !important}
#svcBox .trip-links-name{font-size:13px !important;font-weight:650 !important;color:var(--ink-2) !important}
#svcBox .trip-links-ico{width:24px !important;height:24px !important}
#svcBox .svc-toggle{min-height:34px !important;padding:5px 11px !important;font-size:12.5px !important;
  border:1px solid var(--line) !important;border-radius:9px !important;background:var(--surface-2) !important;color:var(--ink-2) !important}
#svcBox.svc-collapsed > #svcLinks{display:none !important}
#svcBox > #svcLinks{padding:4px 0 12px !important}
/* season banner is already represented by the 新年 quick pick; hide the extra promotion strip */
#nyBanner{display:none !important}
.meta-row{margin:12px 2px 8px !important}
.day-nav{box-shadow:0 8px 22px -18px rgba(24,29,36,.5),0 2px 6px rgba(24,29,36,.04) !important;margin-bottom:10px !important}
.day-head{margin:2px 2px 10px !important;gap:6px !important}
.day-head .dh-count{font-weight:500}
/* multi-day block: explain that these are ongoing events, not events starting on the selected day */
.day-multi .de-meta.p63-multi-note{display:block;margin-top:2px;font-size:12px;line-height:1.45;color:var(--muted);white-space:normal}
.day-multi summary{align-items:center}
/* cards: calmer, essential info first; source/description/report remain in the detail dialog */
#list .card{padding:14px 15px 12px !important;gap:7px !important;border-radius:14px !important;box-shadow:0 1px 2px rgba(15,23,42,.035) !important}
#list .card:hover{box-shadow:0 8px 22px -16px rgba(24,42,91,.3) !important}
#list .card-title{font-size:16.5px !important;line-height:1.35 !important;font-weight:700 !important;letter-spacing:0 !important}
#list .card-desc,#list .card .src,#list .card .card-report,#list .card .tr-badge{display:none !important}
#list .card .card-flags{margin:0 !important;gap:5px !important}
#list .card .when-badge{margin:0 !important;padding:2px 7px !important;font-size:10px !important}
#list .card-info{gap:4px 12px !important;font-size:12.5px !important;line-height:1.45 !important}
#list .card-foot{margin-top:3px !important;gap:8px !important;align-items:center !important;flex-wrap:wrap}
#list .card-foot .trip-add{margin-inline-start:auto !important;min-height:36px !important}
#list .card-foot .pill{font-size:11px !important;padding:2px 8px !important}
#list .card-foot .price{font-size:12px !important}
/* explicit event date pill at the top of every card */
.p63-when{display:inline-flex;align-self:flex-start;align-items:center;flex-wrap:wrap;gap:5px 6px;
  padding:3px 9px;border-radius:7px;background:var(--blue-soft);color:var(--blue-strong);
  font-size:12px;font-weight:750;line-height:1.35;letter-spacing:.1px}
.p63-when-tag{font-size:10px;font-weight:650;padding:0 6px;border-radius:999px;background:rgba(255,255,255,.72);
  border:1px solid var(--blue-line);color:var(--blue-strong)}
@media (max-width:720px){
  .hero{padding-bottom:44px !important}
  .hero-inner{padding-top:15px !important}
  .hero h1{font-size:27px !important;margin-bottom:7px !important}
  .hero .sub{font-size:12px !important;line-height:1.5 !important}
  .controls{margin-top:-22px !important}
  .p63-guide{padding:8px 11px;gap:4px 8px;font-size:11.5px;border-radius:11px}
  .p63-guide-arrow{display:none}
  .p63-guide-steps{gap:3px 10px}
  .tabs{margin-top:8px !important}
  .tab{padding:8px 10px !important;font-size:13.5px !important;min-height:36px}
  #quickChips{margin-top:8px !important}
  #svcBox{margin-top:8px !important}
  .day-head{margin-top:4px !important}
  #list .card-title{font-size:16px !important}
  #list .card-foot .trip-add{min-height:38px !important}
}
@media (prefers-color-scheme:dark){
  .p63-guide{border-color:#2b3a5e;background:linear-gradient(135deg,#1a2439,#182236)}
  .p63-guide-title{color:#b9c9ff}
  .p63-guide-step b{background:#5a72e0}
  .p63-guide-arrow{color:#6b7ca3}
  .p63-when{background:#1e2b4c;color:#c6d5ff}
  .p63-when-tag{background:#24345a;border-color:#364a7c;color:#c6d5ff}
  #quickChips .qchip{background:var(--surface) !important}
}
</style>
</head>'''
once('</head>', CSS, "head css")

T.write_text(s, encoding="utf-8")
print("patched template", len(orig), "->", len(s), "chars")
