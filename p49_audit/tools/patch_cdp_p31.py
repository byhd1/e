from pathlib import Path
p = Path("tests/_cdp_p31_test.js")
t = p.read_text(encoding="utf-8")
def rep(old, new, n=1):
    global t
    assert t.count(old) == n, (old[:80], t.count(old))
    t = t.replace(old, new)
# collect legacy text and raw PV marker in dailyDom rows
rep("pv:+(tr.querySelector('.pvcell b')||{}).textContent||0,uv:",
    "pv:+(tr.querySelector('.pvcell b')||{}).textContent||0,pvTxt:(tr.querySelector('.pvcell b')||{}).textContent||'',legacy:(tr.querySelector('.oldnote')||{}).textContent||'',uv:")
# expectedDelta: only compare adjacent days that both have page-open values
old = '''function expectedDelta(rows, i) { // rows are newest-first; i indexes displayed rows
  const cur = rows[i]; const older = rows[i + 1]; if (!older) return "—";
  const d = cur.pv - older.pv; return d > 0 ? "▲ +" + d : d < 0 ? "▼ −" + Math.abs(d) : "0";
}'''
new = '''function expectedDelta(rows, i) { // rows are newest-first; only compare adjacent new-metric days
  const cur = rows[i]; const older = rows[i + 1]; if (!older || cur.pvTxt === "—" || older.pvTxt === "—") return "—";
  const d = cur.pv - older.pv; return d > 0 ? "▲ +" + d : d < 0 ? "▼ −" + Math.abs(d) : "0";
}'''
rep(old, new)
# rows / allDays
old = '''const archMap = Object.fromEntries((ARCH.days || []).map(d => [d.date, d]));
const rows = zh.rows;
check("P33 每日明细只来自新口径窗口（日期倒序、含今日、不含旧会话天数）", rows.length === vDays.length && rows.map(r => r.date).join(",") === vDays.join(",") && rows.every((r, i) => i === 0 || rows[i - 1].date > r.date) && rows.every(r => r.date >= VS) && rows[0].date === TODAY && rows[0].today && rows[0].badge === "今天" && /^周[日一二三四五六]$/.test(rows[0].dow), JSON.stringify(rows.map(r => [r.date, r.pv, r.uv, r.delta])) + " vs " + JSON.stringify(vDays));
let archOk = true; rows.forEach(r => { if (r.date !== TODAY) { const a = archMap[r.date]; if (!a || r.pv !== (a.views || 0) || r.uv !== a.uv) archOk = false; } });
check("P33 历史行页面打开/访客与归档 JSON 一致（旧日期不显示）；今日行为实时口径", archOk && rows[0].pv >= 0 && rows[0].uv >= 0, "today=" + rows[0].pv + "/" + rows[0].uv);
// ratio / delta / pbar
let mathOk = true; rows.forEach((r, i) => { const expRatio = r.uv ? (r.pv / r.uv).toFixed(1) + "×" : "—"; if (r.ratio !== expRatio) mathOk = false; if (r.delta !== expectedDelta(rows, i)) mathOk = false; if (r.pv > 0 && !r.bar) mathOk = false; });
check("P33 打开/访客比、较前日（▲/▼/—）、PV 强度条逐行计算正确", mathOk, rows.map(r => `${r.date} ${r.pv}/${r.uv} ${r.ratio} ${r.delta} ${r.deltaCls}`).join(" | "));
// KPI
const sumPv = rows.reduce((s, r) => s + r.pv, 0), sumUv = rows.reduce((s, r) => s + r.uv, 0);
let peak = { pv: -1, date: "" }; rows.slice().reverse().forEach(r => { if (!peak.date || r.pv > peak.pv) peak = { pv: r.pv, date: r.date }; });
const expAvg = (sumPv / rows.length).toFixed(1);'''
new = '''const archMap = Object.fromEntries((ARCH.days || []).map(d => [d.date, d]));
const rows = zh.rows;
const allDays = (ARCH.days || []).map(d => d.date); if (!allDays.includes(TODAY)) allDays.unshift(TODAY);
const pvRows = rows.filter(r => r.pvTxt !== "—");
check("P49 每日历史包含全部归档天（日期倒序、含今日与旧会话天）", rows.length === allDays.length && rows.map(r => r.date).join(",") === allDays.slice().sort().reverse().join(",") && rows.every((r, i) => i === 0 || rows[i - 1].date > r.date) && (!ARCH.started || rows.every(r => r.date >= ARCH.started)) && rows[0].date === TODAY && rows[0].today && rows[0].badge === "今天" && /^周[日一二三四五六]$/.test(rows[0].dow), JSON.stringify(rows.map(r => [r.date, r.pvTxt, r.legacy, r.uv])) + " vs " + JSON.stringify(allDays));
let archOk = true, legacyOk = true; rows.forEach(r => { if (r.date === TODAY) return; const a = archMap[r.date]; if (!a) { archOk = false; return; } if (r.date >= VS) { if (r.pvTxt !== String(a.views == null ? 0 : a.views) || r.uv !== a.uv || r.legacy) archOk = false; } else { if (r.pvTxt !== "—") archOk = false; if (r.legacy !== "旧会话 " + (a.pv == null ? 0 : a.pv)) legacyOk = false; if (r.uv !== a.uv) archOk = false; } });
check("P49 历史行：新口径天 PV/UV 与归档一致；旧天显示 — 与旧会话数；今日实时", archOk && legacyOk && rows[0].pv >= 0 && rows[0].uv >= 0, "today=" + rows[0].pv + "/" + rows[0].uv + " legacy=" + rows.filter(r => r.legacy).map(r => r.legacy).join(","));
// ratio / delta / pbar
let mathOk = true; rows.forEach((r, i) => { const hasPv = r.pvTxt !== "—"; const expRatio = hasPv && r.uv ? (r.pv / r.uv).toFixed(1) + "×" : "—"; if (r.ratio !== expRatio) mathOk = false; if (r.delta !== expectedDelta(rows, i)) mathOk = false; if (hasPv && r.pv > 0 && !r.bar) mathOk = false; if (!hasPv && r.bar) mathOk = false; });
check("P49 打开/访客比、较前日（仅相邻新口径天可比）、PV 强度条逐行计算正确", mathOk, rows.map(r => `${r.date} ${r.pvTxt}/${r.uv} ${r.ratio} ${r.delta} ${r.deltaCls}`).join(" | "));
// KPI
const sumPv = pvRows.reduce((s, r) => s + r.pv, 0), sumUv = rows.reduce((s, r) => s + r.uv, 0);
let peak = { pv: -1, date: "" }; pvRows.slice().reverse().forEach(r => { if (!peak.date || r.pv > peak.pv) peak = { pv: r.pv, date: r.date }; });
const expAvg = (sumPv / pvRows.length).toFixed(1);'''
rep(old, new)
# KPI check wording unchanged values; adjust expected note name maybe only check string
rep('check("P33 KPI 与明细一致：页面打开合计 / 日均 / 单日最高及日期 / UV 合计 / N 天有记录"',
    'check("P49 KPI 与明细一致：PV 合计/日均/单日最高（仅新口径天）；访客合计含全部天；N 天有记录"')
# add EN/RU legacy check after RU block
anchor = '''await scrollDaily(14); await shot("p31_daily_ru_1280.png");
// 7) mobile 390 (return zh)'''
add = '''await scrollDaily(14); await shot("p31_daily_ru_1280.png");
const legEn = (en.rows.find(r => r.legacy) || {}).legacy || "", legRu = (ru.rows.find(r => r.legacy) || {}).legacy || "";
check("P49 EN/RU 历史旧会话数已本地化（Legacy sessions / Старые сессии）", /^Legacy sessions: \\d+$/.test(legEn) && /^Старые сессии: \\d+$/.test(legRu), JSON.stringify({ legEn, legRu }));
// 7) mobile 390 (return zh)'''
rep(anchor, add)
p.write_text(t, encoding="utf-8")
print("patched _cdp_p31_test.js len", len(t))
