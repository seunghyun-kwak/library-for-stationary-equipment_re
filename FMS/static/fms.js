/* FMS 프런트 — 설비 하나를 골라 6개 탭에 데이터를 붙인다. 모든 데이터는 /api/* 에서 온다. */
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const fmt = n => (n ?? 0).toLocaleString();
const fdate = s => { s = String(s || ""); return /^\d{8}$/.test(s) ? `${s.slice(0,4)}-${s.slice(4,6)}-${s.slice(6,8)}` : s; };   // MAPS 는 20220718 꼴
let TAG = "", EQ = null, CACHE = {};

function toast(msg, ms = 2600){ const t = $("toast"); t.textContent = msg; t.classList.remove("hidden"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.add("hidden"), ms); }
function badgeCls(s){ s = s || ""; if(/조치필요|이상|불량|미결|재발|반복|open|recur|repeat/i.test(s)) return "b-bad"; if(/주의|경향|미점검|후속|followup|보류|임시/.test(s)) return "b-warn"; if(/양호|정상|완료|paper|서류/.test(s)) return "b-ok"; if(/없음/.test(s)) return "b-none"; return "b-etc"; }
const VERDICT_KO = {repeat:"동일부위 반복", recur:"재발", open:"미결", followup:"후속이상", paper:"서류미비 의심", unknown:"미상"};
const vko = v => VERDICT_KO[v] || v || "";
async function api(path){ if(CACHE[path]) return CACHE[path]; const r = await fetch(path); const j = await r.json(); if(r.ok) CACHE[path] = j; return j; }
function closeModal(id){ $(id).classList.add("hidden"); document.body.classList.remove("overflow-hidden"); }
function openModalEl(id){ $(id).classList.remove("hidden"); document.body.classList.add("overflow-hidden"); }
document.querySelectorAll(".modal").forEach(m => m.addEventListener("click", e => { if(e.target === m) closeModal(m.id); }));

/* ───── 360 메뉴 (클릭 토글 — hover 만으로는 터치·좁은 창에서 열리지 않는다) ───── */
function toggleNav360(force){
  const m = $("nav360Menu"); const open = force !== undefined ? force : m.classList.contains("hidden");
  m.classList.toggle("hidden", !open); m.classList.toggle("block", open);
}
document.addEventListener("click", e => { if(!e.target.closest("#nav360")) toggleNav360(false); });
document.querySelectorAll("#nav360Menu button, #nav360Menu a").forEach(b => b.addEventListener("click", () => toggleNav360(false)));

/* ───── 검색 ───── */
let sT;
$("q").addEventListener("input", e => { clearTimeout(sT); const q = e.target.value.trim(); if(q.length < 2){ $("sugg").classList.add("hidden"); return; } sT = setTimeout(async () => {
  const rows = await (await fetch("/api/search?q=" + encodeURIComponent(q))).json();
  const box = $("sugg"); box.innerHTML = rows.length ? rows.map(r => `<div data-id="${esc(r.id)}"><span class="mono font-bold">${esc(r.id)}</span><span class="text-outline">${esc(r.plant)}</span><span class="text-outline">${esc(r.type)}</span><span class="ml-auto text-outline">${r.n ? "점검 " + r.n + "건 · " + esc(r.last) : ""}</span></div>`).join("") : `<div class="text-outline">일치하는 설비가 없습니다</div>`;
  box.classList.remove("hidden"); box.querySelectorAll("div[data-id]").forEach(d => d.onclick = () => { box.classList.add("hidden"); $("q").value = ""; loadEquipment(d.dataset.id); });
}, 250); });
$("q").addEventListener("keydown", e => { if(e.key === "Enter"){ const v = e.target.value.trim(); if(v){ $("sugg").classList.add("hidden"); loadEquipment(v); } } if(e.key === "Escape") $("sugg").classList.add("hidden"); });
document.addEventListener("click", e => { if(!e.target.closest("#sugg") && e.target !== $("q")) $("sugg").classList.add("hidden"); });
$("plantSel").addEventListener("change", e => { const p = e.target.value; if(p) openCat("equipment", p); });

/* ───── 탭 ───── */
document.querySelectorAll("#tabs .tabbtn").forEach(b => b.onclick = () => {
  document.querySelectorAll("#tabs .tabbtn").forEach(x => { x.classList.remove("on"); x.classList.add("text-on-surface-variant"); });
  b.classList.add("on"); b.classList.remove("text-on-surface-variant");
  const t = b.dataset.tab;
  document.querySelectorAll("[data-sec]").forEach(sec => { sec.style.display = (t === "all" || sec.dataset.sec.split(" ").includes(t)) ? "" : "none"; });
  const left = $("colLeft"), right = $("colRight");
  const leftVisible = [...left.children].some(c => c.style.display !== "none"), rightVisible = [...right.children].some(c => c.style.display !== "none");
  left.style.display = leftVisible ? "" : "none"; right.style.display = rightVisible ? "" : "none";
  left.className = (leftVisible && !rightVisible) ? "xl:col-span-12 flex flex-col gap-unit-base" : "xl:col-span-5 flex flex-col gap-unit-base";
  right.className = (rightVisible && !leftVisible) ? "xl:col-span-12 flex flex-col gap-unit-base" : "xl:col-span-7 flex flex-col gap-unit-base";
});

/* ───── 설비 로드 ───── */
async function loadEquipment(tag){
  TAG = tag; CACHE = {};
  history.replaceState(null, "", "/?tag=" + encodeURIComponent(tag));
  try { localStorage.setItem("fms.lastTag", tag); } catch(e) {}
  $("empty").classList.add("hidden"); $("eqWrap").style.display = "";
  $("eqTag").textContent = tag; $("eqName").textContent = "불러오는 중…";
  const r = await fetch("/api/equipment/" + encodeURIComponent(tag));
  if(!r.ok){ $("eqName").textContent = ""; $("eqMeta").innerHTML = `<span class="text-error">이 설비의 이력이 eCMS 캐시·equipment.json 어디에도 없습니다.</span>`; $("tiles").innerHTML = ""; ["edisonBody","dmBody","rbiBody","ncrBody","ecmsBody","mapsBody"].forEach(id => $(id).innerHTML = `<span class="text-outline">—</span>`); return; }
  EQ = await r.json(); renderHeader(EQ);
  loadEdison(); loadDamage(); loadRbi(); loadNcr(); loadEcms(); loadMaps();
}
function renderHeader(e){
  $("eqIcon").textContent = e.icon; $("eqTypeSmall").textContent = e.type; $("eqTag").textContent = e.tag; $("eqName").textContent = e.name || e.type || "—";
  $("eqPlant").textContent = e.plant || "—"; $("dockTag").textContent = e.tag + " Quick Actions"; $("synced").textContent = e.synced;
  $("dockOld").href = "http://localhost:5000/equipment/" + encodeURIComponent(e.tag); $("m1oldLink").href = $("dockOld").href;
  $("crumb").innerHTML = `<span class="text-outline">${esc(e.plant || "공장 미상")}</span><span class="text-outline-variant">/</span><span class="text-outline">${esc(e.unit || e.plant_raw || "")}</span><span class="text-outline-variant">/</span><span class="font-bold">${esc(e.tag)}${e.name ? " (" + esc(e.name) + ")" : ""}</span>` + (e.plant_raw && e.plant_raw !== e.plant ? `<span class="bg-surface-container px-2 py-0.5 rounded text-[11px] border border-outline-variant/20" title="eCMS 원본 팀명">eCMS: ${esc(e.plant_raw)}</span>` : "");
  const meta = [["종류", e.type + (e.type_detail ? " · " + e.type_detail : "")], ["재질", e.material], ["유체", e.fluid], ["운전", [e.op_temp, e.op_press].filter(Boolean).join(" · ")], ["규격", e.size]].filter(x => x[1]);
  $("eqMeta").innerHTML = meta.map(([k, v]) => `<span>${k}: <strong class="text-on-surface font-semibold">${esc(v)}</strong></span>`).join(`<span class="text-outline-variant">•</span>`) || `<span class="text-outline">설계정보 없음 — 정치기계 이력·equipment.json 에 재질·운전조건이 없는 설비</span>`;
  const t = e.tiles, tile = (title, big, sub, foot, cls = "", dot = "bg-outline") => `<div class="p-2.5 bg-surface-container-lowest border border-outline-variant/30 rounded-lg min-w-0 shadow-sm"><div class="flex items-center justify-between text-[11px] text-outline font-medium"><span class="truncate">${title}</span><span class="w-2 h-2 rounded-full ${dot} shrink-0"></span></div><div class="mt-1"><div class="mono text-[17px] font-bold leading-tight truncate ${cls}">${big}</div><div class="text-[11px] font-semibold mt-0.5 truncate">${sub}</div></div><div class="text-[10px] text-outline mono mt-1 pt-1 border-t border-outline-variant/20 truncate" title="${esc(foot)}">${esc(foot)}</div></div>`;
  $("tiles").innerHTML =
    tile("RBI (API 581)", "미연동", "평가 데이터 없음", "등급 표시 안 함 — RBI 탭에 입력 참고값") +
    tile("NCR 현황", `${t.ncr.open ? '<span class="text-error">미결 ' + t.ncr.open + '건</span>' : '미결 없음'}`, `사건 ${t.ncr.total}건 (아카이브 ${t.ncr.total - (t.ncr.live_open || 0)} · 추적 ${t.ncr.live_open || 0})`, t.ncr.headline || "—", "", t.ncr.open ? "bg-error" : "bg-outline") +
    tile("MAPS 검사보고서", t.maps.available ? `${t.maps.n}건` : "미연결", t.maps.last ? esc(fdate(t.maps.last.date)) + " " + esc(t.maps.last.group || "") : (t.maps.available ? "보고서 없음" : "공유폴더 접근 불가"), t.maps.last ? t.maps.last.title : "") +
    tile("ECMS 최근점검", esc(t.ecms.date || "—"), `<span class="badge ${badgeCls(t.ecms.state)}">${esc(t.ecms.state || "기록 없음")}</span> ${esc(t.ecms.item)}`, `총 ${t.ecms.n}건 · 조치필요/이상 ${t.ecms.n_bad}건${t.ecms.last_bad ? " (최근 " + t.ecms.last_bad + ")" : ""}`, "", /조치필요|이상/.test(t.ecms.state) ? "bg-error" : "bg-secondary");
  $("cntEdison").textContent = e.counts.edison; $("cntEcms").textContent = e.counts.ecms; $("cntNcr").textContent = e.counts.ncr_open || e.counts.ncr; $("cntMaps").textContent = e.counts.maps;
  $("ncrBadge").textContent = e.counts.ncr_open ? `미결 ${e.counts.ncr_open}건` : `사건 ${e.counts.ncr}건`;
}

/* ───── EDISON ───── */
async function loadEdison(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/edison`);
  $("edisonBadge").textContent = d.source ? "출처: " + d.source : "설계정보 없음";
  const kv = (o, keys) => keys.map(([k, f]) => `<dt>${k}</dt><dd>${esc(o[f]) || '<span class="text-outline font-normal">—</span>'}</dd>`).join("");
  $("edisonBody").innerHTML = `
    <div class="grid grid-cols-2 gap-unit-sm mb-unit-sm">
      <div class="p-unit-sm bg-surface-container-low rounded"><div class="text-[11px] text-on-surface-variant mb-1">설계 조건</div><dl class="kv">${kv(d.design, [["압력","pressure"],["온도","temp"],["두께","thickness"],["부식여유","corr_allow"]])}</dl></div>
      <div class="p-unit-sm bg-surface-container-low rounded"><div class="text-[11px] text-on-surface-variant mb-1">운전 조건</div><dl class="kv">${kv(d.operating, [["압력","pressure"],["온도","temp"],["유체","fluid"]])}<dt>재질</dt><dd>${esc(d.material) || '<span class="text-outline font-normal">—</span>'}</dd></dl></div>
    </div>
    <div class="flex items-center justify-between mb-1"><span class="text-[12px] font-semibold">연동 도면 (Back_Data/EDISON)</span><span class="text-[11px] text-outline">${d.drawings.length}건</span></div>
    ${d.drawings.length ? `<div class="grid grid-cols-2 md:grid-cols-3 gap-unit-xs">${d.drawings.map(f => `<a href="/edison/${encodeURIComponent(f.filename)}" target="_blank" class="block rounded bg-surface-container-high p-unit-xs hover:bg-surface-container"><div class="w-full h-14 bg-surface-container-lowest rounded flex items-center justify-center mb-1"><span class="material-symbols-outlined text-[28px] text-error">${f.kind === "PDF" ? "picture_as_pdf" : "draft"}</span></div><div class="mono text-[11px] font-bold truncate" title="${esc(f.filename)}">${esc(f.filename)}</div><div class="text-[10px] text-on-surface-variant">${f.kind} · ${f.size_kb} KB</div></a>`).join("")}</div>`
      : `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant">이 설비 태그와 이름이 맞는 도면 파일이 <span class="mono">Back_Data/EDISON</span> 에 없습니다. EDISON DMS 직접 연동은 되어 있지 않습니다.</div>`}
    <div class="mt-unit-sm text-[11px] text-outline">관련 법규(PSM·고압가스·에너지이용합리화법) 적용 여부는 원본에 구조화된 값이 없어 표시하지 않습니다.</div>`;
}

/* ───── Damage Mechanism ───── */
async function loadDamage(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/damage`);
  let h = "";
  if(d.linked.length){
    h += `<div class="text-[11px] text-on-surface-variant mb-1">NCR 이력에서 확인된 손상기구 — <b class="text-[#1e8c3a]">확정</b> 검사원이 [원인]에 적음 · <b class="text-[#8a6500]">추정</b> 엔진 1순위(보통 이상)</div><div class="grid grid-cols-1 md:grid-cols-2 gap-unit-xs mb-unit-sm">` +
      d.linked.slice(0, 4).map((m, i) => `<div class="p-unit-sm ${i === 0 ? "bg-surface-container-high/50 border-l-2 border-error" : "bg-surface-container-low border-l-2 border-secondary"} rounded"><div class="flex items-center justify-between gap-2 mb-1"><span class="mono text-[11px] ${i === 0 ? "bg-error-container text-on-error-container" : "bg-surface-container"} px-2 py-0.5 rounded font-bold">${i + 1}순위 · ${esc(m.id)}</span><span class="text-[11px]">${m.n_confirmed ? `<span class="badge src-c">확정 ${m.n_confirmed}</span>` : ""} ${m.n_estimated ? `<span class="badge src-e">추정 ${m.n_estimated}</span>` : ""}</span></div><div class="font-bold">${esc(m.title)}</div><div class="text-[11px] text-on-surface-variant mt-1">${esc(m.cat)} · 최근 NCR ${esc(m.last)}</div><div class="text-[11px] text-outline mt-1 clamp3">${m.events.slice(0, 2).map(e => esc(e.title)).join("<br>")}</div></div>`).join("") + `</div>`;
  } else h += `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant mb-unit-sm">이 설비에 붙은 NCR 손상기구 기록이 없습니다.</div>`;
  if(d.live && d.live.candidates){
    h += `<div class="pt-unit-xs border-t border-surface-container"><div class="text-[11px] text-on-surface-variant mb-1">엔진 즉석 판정 — 입력: <span class="mono">${esc(d.live.source)}</span> <span class="text-outline">(원문 일부: “${esc(d.live.text.slice(0, 90))}…”)</span></div>` +
      d.live.candidates.map((c, i) => `<div class="flex items-start gap-2 py-1 border-b border-dashed border-outline-variant/30"><span class="mono text-[11px] w-4 text-outline">${i + 1}</span><div class="flex-1"><span class="font-semibold">${esc(c.title)}</span> <span class="mono text-[11px] text-outline">${esc(c.id)}</span> <span class="badge ${/높음/.test(c.confidence) ? "b-bad" : /보통/.test(c.confidence) ? "b-warn" : "b-none"}">${esc(c.confidence)} · ${c.score}점</span><div class="text-[11px] text-on-surface-variant">${c.evidence.map(esc).join(" · ")}</div></div></div>`).join("") +
      (d.live.excluded.length ? `<div class="text-[11px] text-outline mt-1">배제: ${d.live.excluded.map(e => esc(e.title) + " (" + esc(e.reason.slice(0, 40)) + ")").join(" · ")}</div>` : "") +
      `<div class="text-[11px] text-outline mt-1">신뢰도 '낮음' 이하는 참고값입니다. 재질·운전온도가 없으면 게이트를 적용하지 못합니다.</div></div>`;
  } else if(d.live && d.live.error) h += `<div class="text-[11px] text-error">판정 오류: ${esc(d.live.error)}</div>`;
  else h += `<div class="text-[11px] text-outline">즉석 판정에 쓸 소견 원문(성적서 본문·정치기계 이력·NCR 문제점)이 없습니다.</div>`;
  $("dmBody").innerHTML = h;
}

/* ───── RBI ───── */
async function loadRbi(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/rbi`), i = d.inputs;
  $("rbiBody").innerHTML = `<div class="p-unit-sm bg-surface-container-low rounded mb-unit-sm text-on-surface-variant"><span class="material-symbols-outlined text-[15px] text-outline align-middle">info</span> ${esc(d.reason)}</div>
    <div class="text-[11px] text-on-surface-variant mb-1">평가에 쓰일 수 있는 이 시스템의 값 (PoF 참고)</div><dl class="kv p-unit-sm bg-surface-container-low rounded">
    <dt>NCR 사건</dt><dd>${i.ncr_events}건 ${i.ncr_open ? `<span class="badge b-bad">미결 ${i.ncr_open}</span>` : ""}</dd>
    <dt>손상기구</dt><dd>${i.mechanisms.length ? i.mechanisms.map(m => esc(m.title) + (m.confirmed ? ` <span class="badge src-c">확정 ${m.confirmed}</span>` : "") + (m.estimated ? ` <span class="badge src-e">추정 ${m.estimated}</span>` : "")).join("<br>") : "—"}</dd>
    <dt>eCMS 조치필요·이상</dt><dd>${i.ecms_bad_count}건 / 총 ${i.ecms_total}건 ${i.ecms_last_bad ? "(최근 " + esc(i.ecms_last_bad) + ")" : ""}</dd>
    <dt>재질 · 유체</dt><dd>${esc(i.material) || "—"} · ${esc(i.fluid) || "—"}</dd><dt>운전</dt><dd>${esc(i.op_temp) || "—"} · ${esc(i.op_press) || "—"}</dd></dl>
    <div class="text-[11px] text-outline mt-1">CoF(누출 결과)는 보유량·공정 위치 정보가 필요해 여기서 산출하지 않습니다.</div>`;
}

/* ───── NCR ───── */
async function loadNcr(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/ncr`);
  const live = d.live.map(n => { const s = n.sections || {}; return card({
    no: n.ncr_no, title: n.title, status: n.status, verdict: "", date: n.issue_date, due: n.due_date, src: "업무흐름 추적", urgency: n.urgency,
    issue: s["문제점"] || s.issue || "", cause: (n.dm_name ? `[${n.dm_id}] ${n.dm_name} · ` : "") + (s["원인"] || s.cause || ""), plan: s["대책"] || s.plan || "",
    foot: `담당 ${n.owner || "—"} · 기한 ${n.due_date || "—"}${n.closed_date ? " · 종결 " + n.closed_date : ""}`, works: n.works || [], mechs: [] }); });
  const arch = d.archive.map(a => card({
    no: a.ncr_no, title: a.title, status: a.status, verdict: vko(a.verdict), date: a.date, last: a.last_date, src: a.source === "archive" ? "NCR 아카이브" : "NCR 색인", revisions: a.revisions,
    issue: a.issue, cause: a.cause, plan: a.plan, foot: `${a.drafter ? "기안 " + a.drafter + " · " : ""}${a.drafted_at || a.last_date || ""}${a.revisions > 1 ? " · 문서 " + a.revisions + "건" : ""}`, path: a.source_path, works: [], mechs: a.mechanisms || [] }));
  const note = `<div class="text-[11px] text-outline">${d.archive_available ? "아카이브(공유폴더) 연결됨 — 미결 판정은 미결 NCR 검출 규칙(제목 코어 묶기·eCMS 교차검증)을 그대로 씁니다." : "아카이브(공유폴더)에 닿지 않아 NCR 색인(추출본)으로만 표시합니다. 미결 판정은 없습니다."}</div>`;
  $("ncrBody").innerHTML = (live.length || arch.length) ? live.join("") + arch.join("") + note : `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant">이 설비의 NCR 기록이 없습니다.</div>` + note;
  $("ncrBody").querySelectorAll(".ncrcard").forEach(c => c.querySelector(".ncrhead").onclick = () => c.querySelector(".ncrbody").classList.toggle("hidden"));
}
function card(x){
  const st = x.verdict || x.status || "";
  return `<div class="ncrcard bg-surface-container-low/70 rounded-lg border border-outline-variant/40 p-unit-sm"><div class="ncrhead flex items-center justify-between gap-2 flex-wrap cursor-pointer"><div class="flex items-center gap-2 flex-wrap"><span class="mono text-[12px] font-bold ${/미결|재발|반복|발행|임시|부분/.test(st) ? "text-error bg-error-container/40" : "text-secondary bg-surface-container-high"} px-2 py-0.5 rounded">${esc(x.no || "NCR")}</span><span class="font-semibold text-[12.5px]">${esc(x.title)}</span>${st ? `<span class="badge ${badgeCls(st)}">${esc(st)}</span>` : ""}${x.urgency ? `<span class="badge b-etc">${esc(x.urgency)}</span>` : ""}</div><div class="flex items-center gap-2 mono text-[11px] text-on-surface-variant"><span>${esc(x.date || "")}${x.last && x.last !== x.date ? " ~ " + esc(x.last) : ""}</span><span class="text-outline">${esc(x.src)}</span><span class="material-symbols-outlined text-outline text-[18px]">expand_more</span></div></div>
    <div class="ncrbody hidden mt-unit-xs">${x.mechs.length ? `<div class="mb-1 text-[11px]">손상기구: ${x.mechs.map(m => `<span class="badge ${m.source === "확정" ? "src-c" : "src-e"}">${esc(m.title)} · ${m.source}${m.conf ? " " + esc(m.conf) : ""}</span>`).join(" ")}</div>` : ""}
      <div class="grid grid-cols-1 md:grid-cols-3 gap-unit-xs">${[["문제점", x.issue, "text-error", "priority_high"], ["원인 (API 571)", x.cause, "text-on-tertiary-container", "search_insights"], ["보수대책", x.plan, "text-secondary", "build_circle"]].map(([k, v, c, ic]) => `<div class="p-unit-xs bg-surface-container-lowest rounded border border-outline-variant/20"><div class="flex items-center gap-1 text-[11px] ${c} font-bold mb-0.5"><span class="material-symbols-outlined text-[14px]">${ic}</span>${k}</div><p class="text-[12px] leading-snug whitespace-pre-line">${esc(v) || '<span class="text-outline">본문 없음</span>'}</p></div>`).join("")}</div>
      ${x.works.length ? `<div class="mt-1 text-[11px]"><b>작업현황</b> ${x.works.map(w => `${esc(w.log_date)} ${esc(w.team)} ${esc(w.progress)}${w.note ? " — " + esc(w.note) : ""}`).join(" · ")}</div>` : ""}
      <div class="flex items-center justify-between pt-1 mt-1 border-t border-outline-variant/20 text-[11px] mono"><span class="text-on-surface-variant">${esc(x.foot)}</span>${x.path ? `<button class="px-2 py-0.5 bg-surface-container-high rounded" onclick="openPath('ncr', ${JSON.stringify(x.path)})">원문 열기</button>` : ""}</div></div></div>`;
}
async function openPath(source, path){ const r = await fetch(`/open?source=${source}&path=${encodeURIComponent(path)}`); const j = await r.json(); toast(j.ok ? "탐색기에서 열었습니다" : (j.error || "열 수 없습니다")); }

/* ───── ECMS ───── */
let ECMS_ALL = [], ECMS_SHOWN = 8;
async function loadEcms(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/ecms`);
  if(!d.available){ $("ecmsBody").innerHTML = `<div class="text-on-surface-variant">eCMS 캐시가 없습니다.</div>`; return; }
  ECMS_ALL = d.rows; ECMS_SHOWN = 8; $("ecmsMeta").textContent = `캐시 ${d.meta.date_min || ""} ~ ${d.meta.date_max || ""}`;
  renderEcms(d.stationary);
}
function renderEcms(st){
  const rows = ECMS_ALL.slice(0, ECMS_SHOWN);
  let h = `<div class="relative pl-6 flex flex-col gap-unit-sm">` + `<div class="absolute left-2.5 top-2 bottom-2 w-0.5 bg-surface-container-highest"></div>` +
    rows.map((r, i) => `<div class="ecmsrow relative flex flex-col p-unit-xs rounded-lg hover:bg-surface-container-low/80 border border-transparent hover:border-outline-variant/30 cursor-pointer"><div class="absolute -left-[23px] top-2 w-3.5 h-3.5 rounded-full ${/조치필요|이상/.test(r.state) ? "bg-error ring-4 ring-error-container" : "bg-secondary ring-4 ring-surface-container"}"></div>
      <div class="flex items-center justify-between gap-2 flex-wrap"><div class="flex items-center gap-unit-xs flex-wrap"><span class="mono font-bold text-[12px]">${esc(r.date)}</span><span class="badge ${badgeCls(r.state)}">${esc(r.state)}</span><span class="text-[12px] font-semibold">${esc(r.item)}${r.check_type ? ` <span class="text-outline font-normal">${esc(r.check_type)}</span>` : ""}</span>${r.text ? `<span class="material-symbols-outlined text-[15px] text-secondary" title="성적서 소견 본문 있음">description</span>` : ""}</div><div class="flex items-center gap-2 mono text-[11px] text-outline"><span>${esc(r.checker)}</span><span class="material-symbols-outlined text-[18px]">expand_more</span></div></div>
      <div class="ecmsdet hidden mt-unit-xs text-[12px]">${r.position ? `<div class="text-on-surface-variant mb-1">위치: ${esc(r.position)}</div>` : ""}${r.text ? `<pre class="whitespace-pre-wrap font-sans bg-surface-container-low p-unit-xs rounded leading-relaxed">${esc(r.text)}</pre>` : `<div class="text-outline text-[11px]">성적서 소견 본문 미추출${r.report_file ? " — 성적서 PDF는 있음(" + esc(r.report_file.slice(0, 40)) + "…)" : ""}</div>`}
      <div class="flex items-center justify-between pt-1 mt-1 border-t border-outline-variant/20 text-[11px] mono"><span class="text-on-surface-variant">조치결과: ${esc(r.action) || "—"} · ${esc(r.plan)} · 첨부 ${r.attachments.length}</span><span class="text-outline">${esc(r.plant)}</span></div></div></div>`).join("") + `</div>`;
  if(ECMS_ALL.length > ECMS_SHOWN) h += `<div class="flex justify-center mt-2"><button onclick="ECMS_SHOWN += 20; renderEcms(window._st)" class="text-secondary hover:underline text-[12px] flex items-center gap-1">이전 점검 ${ECMS_ALL.length - ECMS_SHOWN}건 더보기 <span class="material-symbols-outlined text-[15px]">keyboard_arrow_down</span></button></div>`;
  if(st && st.length) h += `<div class="mt-unit-sm pt-unit-sm border-t border-outline-variant/30"><div class="text-[12px] font-semibold mb-1">정치기계 검사이력 (문제점·원인·대책) ${st.length}건</div>` + st.slice(0, 6).map(x => `<div class="p-unit-xs bg-surface-container-low rounded mb-1 text-[12px]"><div class="flex items-center gap-2 mono text-[11px]"><b>${esc(x.date)}</b><span>${esc(x.item)}</span>${x.phenomenon ? `<span class="badge b-etc">${esc(x.phenomenon)}</span>` : ""}${x.ncr_no ? `<span class="badge b-warn">${esc(x.ncr_no)}</span>` : ""}<span class="ml-auto badge ${badgeCls(x.status)}">${esc(x.status) || "—"}</span></div>${x.issue ? `<div class="mt-1"><b>문제점</b> ${esc(x.issue)}</div>` : ""}${x.cause ? `<div><b>원인</b> ${esc(x.cause)}</div>` : ""}${x.countermeasure ? `<div><b>대책</b> ${esc(x.countermeasure)}</div>` : ""}${x.action ? `<div><b>조치</b> ${esc(x.action)}</div>` : ""}</div>`).join("") + `</div>`;
  window._st = st; $("ecmsBody").innerHTML = h;
  $("ecmsBody").querySelectorAll(".ecmsrow").forEach(r => r.onclick = () => r.querySelector(".ecmsdet").classList.toggle("hidden"));
}

/* ───── MAPS ───── */
async function loadMaps(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/maps`);
  if(!d.available){ $("mapsBody").innerHTML = `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant">MAPS 공유폴더(\\\\daesan …)에 지금 접근할 수 없습니다.</div>`; $("mapsMeta").textContent = "미연결"; return; }
  $("mapsMeta").textContent = `${d.total}건`;
  if(!d.rows.length){ $("mapsBody").innerHTML = `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant">MAPS 검사보고서가 없습니다.</div>`; return; }
  $("mapsBody").innerHTML = `<div class="overflow-x-auto"><table class="w-full text-left text-[12px]"><thead><tr class="bg-surface-container text-on-surface-variant text-[11px] uppercase"><th class="py-unit-xs px-unit-sm">구분 / 일자</th><th class="py-unit-xs px-unit-sm">보고서</th><th class="py-unit-xs px-unit-sm">항목 · 주기</th><th class="py-unit-xs px-unit-sm">상태</th><th class="py-unit-xs px-unit-sm text-right">첨부</th></tr></thead><tbody class="divide-y divide-surface-container-low">` +
    d.rows.map(r => `<tr class="hover:bg-surface-container-low/70"><td class="py-unit-sm px-unit-sm mono text-secondary font-bold whitespace-nowrap">${esc(r.group || r.kind || "")}<div class="text-[10px] text-outline font-normal">${esc(fdate(r.date))}</div></td><td class="py-unit-sm px-unit-sm font-semibold">${esc(r.title)}<div class="text-[11px] text-outline mono">${esc(r.insnr)} · ${esc(r.equnr)}</div></td><td class="py-unit-sm px-unit-sm text-on-surface-variant">${esc(r.item || "")}${r.period ? " · " + esc(r.period) : ""}</td><td class="py-unit-sm px-unit-sm"><span class="badge ${badgeCls(r.status)}">${esc(r.status || "—")}</span></td><td class="py-unit-sm px-unit-sm text-right">${r.files.map(f => `<button class="p-unit-2xs bg-surface-container hover:bg-surface-container-high rounded inline-flex items-center gap-1 text-[11px] mono ml-1" title="${esc(f.original_name)}" onclick="openPath('maps', ${JSON.stringify(f.relative_path)})"><span class="material-symbols-outlined text-[15px] text-error">${/\.pdf$/i.test(f.original_name) ? "picture_as_pdf" : "attach_file"}</span>${esc((f.original_name || "").slice(0, 18))}</button>`).join("") || '<span class="text-outline">—</span>'}</td></tr>`).join("") + `</tbody></table></div><div class="text-[11px] text-outline mt-1">첨부는 이 PC 의 탐색기로 열립니다 (공유폴더 경로).</div>`;
}

/* ───── 요약창 모달 ───── */
async function openCat(kind, plant){
  openModalEl("catModal"); document.querySelectorAll("#catTabs button").forEach(b => { const on = b.dataset.cat === kind; b.className = "px-2.5 py-1 rounded-md text-[11px] " + (on ? "font-bold bg-primary text-on-primary shadow-sm" : "font-medium text-on-surface-variant hover:text-on-surface"); b.onclick = () => openCat(b.dataset.cat); });
  const meta = {equipment: ["layers", "[설비 현황] 종합", "eCMS 고정장치 분류 · 공장별 분포 · 최근 조치필요"], task: ["assignment_turned_in", "[업무 현황] 검사계획 · NCR · 알람", "업무흐름 DB (inspection.db) 기준"], ai: ["smart_toy", "[분석] Trouble · 취약설비 · 손상기구", "규칙 기반 분석 — 학습 모델이 아닙니다"]}[kind];
  $("catIcon").textContent = meta[0]; $("catTitle").textContent = meta[1]; $("catSub").textContent = meta[2]; $("catBody").innerHTML = "불러오는 중…";
  const d = await api("/api/summary/" + kind);
  if(!d.available){ $("catBody").innerHTML = `<div class="text-on-surface-variant">자료 없음 ${esc(d.error || "")}</div>`; return; }
  if(kind === "equipment"){
    const byPlant = plant ? d.by_plant.filter(p => p.k === plant) : d.by_plant;
    $("catBody").innerHTML = `<div class="grid grid-cols-2 md:grid-cols-4 gap-2 mb-3">${d.by_type.slice(0, 8).map(t => `<div class="p-3 bg-surface-container-low rounded-lg"><div class="text-[11px] text-on-surface-variant">${esc(t.k)}</div><div class="text-[20px] font-bold mono">${fmt(t.n)}<span class="text-[11px] font-normal text-outline">기</span></div></div>`).join("")}</div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-3"><div><div class="text-[12px] font-semibold mb-1">공장(팀)별 점검 기록 ${plant ? "— " + esc(plant) : ""}</div><div class="max-h-60 overflow-auto">${byPlant.map(p => `<div class="flex justify-between py-0.5 border-b border-dashed border-outline-variant/30"><span>${esc(p.k)}</span><span class="mono">${fmt(p.n)}</span></div>`).join("")}</div></div>
      <div><div class="text-[12px] font-semibold mb-1">최근 조치필요 · 이상</div>${d.recent_bad.map(r => `<div class="flex items-center gap-2 py-0.5 border-b border-dashed border-outline-variant/30"><span class="mono text-[11px] text-outline">${esc(r.date)}</span><a href="#" onclick="closeModal('catModal'); loadEquipment(${JSON.stringify(r.machine)}); return false;" class="mono font-bold text-secondary">${esc(r.machine)}</a><span class="text-[11px] text-outline">${esc(r.plant)} · ${esc(r.type)}</span><span class="ml-auto badge ${badgeCls(r.state)}">${esc(r.state)}</span></div>`).join("")}</div></div>
      <div class="text-[11px] text-outline mt-3">고정장치 설비 ${fmt(d.total_machines)}종 · 점검기록 ${fmt(d.total_rows)}건 · EDISON 도면 파일 ${d.edison_files}개 · 캐시 ${esc(d.cache.date_max || "")}까지. RBI 등급 분포는 미연동.</div>`;
  } else if(kind === "task"){
    $("catBody").innerHTML = `<div class="grid grid-cols-2 md:grid-cols-4 gap-2 mb-3">
      <div class="p-3 bg-surface-container-low rounded-lg"><div class="text-[11px] text-on-surface-variant">${d.plan.year} 검사계획 실시율</div><div class="text-[20px] font-bold mono">${d.plan.rate ?? "—"}<span class="text-[11px] font-normal text-outline">%</span></div><div class="text-[11px] text-outline">계획 ${d.plan.total} · 실시 ${d.plan.done} · 지연 ${d.plan.overdue}</div></div>
      <div class="p-3 bg-surface-container-low rounded-lg"><div class="text-[11px] text-on-surface-variant">미조치 NCR</div><div class="text-[20px] font-bold mono text-error">${d.ncr.open}</div><div class="text-[11px] text-outline">긴급 ${d.ncr.urgent} · 기한경과 ${d.ncr.overdue} · 전체 ${d.ncr.total}</div></div>
      <div class="p-3 bg-surface-container-low rounded-lg"><div class="text-[11px] text-on-surface-variant">대기 알람</div><div class="text-[20px] font-bold mono">${d.alarms.length}${d.alarms.length >= 8 ? "+" : ""}</div><div class="text-[11px] text-outline">검사도래 · NCR발행필요 · 리마인드</div></div>
      <div class="p-3 bg-surface-container-low rounded-lg"><div class="text-[11px] text-on-surface-variant">오늘 eCMS 점검 등록</div><div class="text-[20px] font-bold mono">${d.ecms_today}</div><div class="text-[11px] text-outline">캐시 기준 (갱신 후 반영)</div></div></div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-3"><div><div class="text-[12px] font-semibold mb-1">미조치 NCR</div>${d.ncr.list.map(n => `<div class="flex items-center gap-2 py-0.5 border-b border-dashed border-outline-variant/30"><span class="mono text-[11px] text-error font-bold">${esc(n.ncr_no)}</span><a href="#" onclick="closeModal('catModal'); loadEquipment(${JSON.stringify(n.eq_id)}); return false;" class="mono text-secondary">${esc(n.eq_id)}</a><span class="truncate">${esc(n.title)}</span><span class="ml-auto badge ${badgeCls(n.status)}">${esc(n.status)}</span></div>`).join("") || "—"}</div>
      <div><div class="text-[12px] font-semibold mb-1">알람</div>${d.alarms.map(a => `<div class="py-0.5 border-b border-dashed border-outline-variant/30"><span class="badge b-warn">${esc(a.kind)}</span> <a href="#" onclick="closeModal('catModal'); loadEquipment(${JSON.stringify(a.eq_id)}); return false;" class="mono text-secondary">${esc(a.eq_id)}</a> <span class="text-[11px] text-on-surface-variant">${esc(a.message)}</span></div>`).join("") || "—"}</div></div>
      <div class="text-[11px] text-outline mt-3">자세한 관리는 기존 서버 <a class="underline" href="http://localhost:5000/workboard" target="_blank">업무 현황판</a> · <a class="underline" href="http://localhost:5000/ncrboard" target="_blank">NCR 추적</a></div>`;
  } else {
    const t = d.trouble || {top: []};
    $("catBody").innerHTML = `<div class="p-3 bg-surface-container-low rounded-lg mb-3 text-[11px] text-on-surface-variant"><span class="material-symbols-outlined text-[15px] text-secondary align-middle">psychology</span> ${esc(d.engine.note)} 지식베이스 ${d.engine.kb}종.</div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
      <div><div class="text-[12px] font-semibold mb-1"><span class="material-symbols-outlined text-[15px] text-error align-middle">warning</span> Trouble — 최근 30일 조치필요·이상 ${fmt(t.n)}건 / ${fmt(t.machines)}설비</div>${t.top.map(x => `<div class="flex items-center gap-2 py-0.5 border-b border-dashed border-outline-variant/30"><a href="#" onclick="closeModal('catModal'); loadEquipment(${JSON.stringify(x.machine)}); return false;" class="mono font-bold text-secondary">${esc(x.machine)}</a><span class="text-[11px] text-outline">${esc(x.plant)} · ${esc(x.type)}</span><span class="ml-auto mono text-error font-bold">${x.n}</span></div>`).join("")}</div>
      <div><div class="text-[12px] font-semibold mb-1"><span class="material-symbols-outlined text-[15px] text-on-tertiary-container align-middle">query_stats</span> 취약설비 (업무흐름 분석)</div>${(d.weak || []).map(w => `<div class="py-0.5 border-b border-dashed border-outline-variant/30"><a href="#" onclick="closeModal('catModal'); loadEquipment(${JSON.stringify(w.eq_id || "")}); return false;" class="mono font-bold text-secondary">${esc(w.eq_id)}</a> <span class="badge b-warn">${esc((w.flags || w.reasons || w.kind || []).toString())}</span><div class="text-[11px] text-on-surface-variant">${esc(w.opinion || "")}</div></div>`).join("") || "<span class='text-outline'>—</span>"}</div>
      <div><div class="text-[12px] font-semibold mb-1"><span class="material-symbols-outlined text-[15px] text-secondary align-middle">biotech</span> 손상기구 — NCR 연결 설비 수</div>${(d.mechanisms || []).map(m => `<div class="flex items-center gap-2 py-0.5 border-b border-dashed border-outline-variant/30"><span class="truncate">${esc(m.title)}</span><span class="ml-auto mono">${m.n_equip}</span><span class="badge src-c">${m.confirmed}</span><span class="badge src-e">${m.estimated}</span></div>`).join("")}<div class="text-[11px] text-outline mt-1">기구별 설비 목록: 기존 서버 <a class="underline" href="http://localhost:5000/ecms?mode=dm" target="_blank">/ecms 손상기구별</a></div></div></div>`;
  }
}

/* ───── NCR 초안 모달 ───── */
let S1 = {ecms: [], maps: [], ncr: []}, S1TAB = "ecms";
async function openNcrModal(){
  if(!EQ){ toast("설비를 먼저 선택하세요"); return; }
  openModalEl("ncrModal"); ncrGoStep1(); $("ncrModalSub").textContent = `${EQ.tag} (${EQ.name || EQ.type}) · ${EQ.plant}`;
  const [e, m, n] = await Promise.all([api(`/api/equipment/${encodeURIComponent(TAG)}/ecms`), api(`/api/equipment/${encodeURIComponent(TAG)}/maps`), api(`/api/equipment/${encodeURIComponent(TAG)}/ncr`)]);
  S1.ecms = (e.rows || []).slice(0, 40).map(r => ({v: `${r.date} eCMS ${r.item} ${r.state}${r.text ? " — " + r.text.slice(0, 60) : ""}`, label: `${r.date} · ${r.item} · ${r.state}`, sub: r.text ? r.text.slice(0, 100) : (r.position || ""), bad: /조치필요|이상/.test(r.state), text: r.text}));
  S1.maps = (m.rows || []).map(r => ({v: `${fdate(r.date)} MAPS ${r.title}`, label: `${fdate(r.date)} · ${r.group || ""} ${r.title}`, sub: r.item || "", bad: false}));
  S1.ncr = [...n.live.map(x => ({v: `${x.issue_date} NCR ${x.ncr_no} ${x.title}`, label: `${x.issue_date} · ${x.ncr_no} · ${x.title}`, sub: x.status, bad: x.status !== "조치완료"})), ...n.archive.map(x => ({v: `${x.date} NCR ${x.title}`, label: `${x.date} · ${x.title}`, sub: [vko(x.verdict), (x.mechanisms || []).map(z => z.title).join(", ")].filter(Boolean).join(" · "), bad: /open|recur|repeat/.test(x.verdict)}))];
  $("s1nEcms").textContent = S1.ecms.length; $("s1nMaps").textContent = S1.maps.length; $("s1nNcr").textContent = S1.ncr.length;
  document.querySelectorAll(".s1tab").forEach(b => b.onclick = () => { S1TAB = b.dataset.s1; renderS1(); });
  renderS1();
}
function renderS1(){
  document.querySelectorAll(".s1tab").forEach(b => b.className = "s1tab px-3 py-1.5 text-[13px] " + (b.dataset.s1 === S1TAB ? "font-bold border-b-2 border-primary" : "text-on-surface-variant"));
  const list = S1[S1TAB];
  $("s1Body").innerHTML = list.length ? list.map((x, i) => `<label class="flex items-start gap-2 p-2 rounded-lg border ${x.bad ? "border-error/40 bg-error-container/10" : "border-outline-variant/30"} hover:bg-surface-container-low cursor-pointer"><input type="checkbox" class="hist mt-0.5" data-k="${S1TAB}" data-i="${i}" ${x.bad && i < 3 ? "checked" : ""} onchange="updSel()"><div><div class="font-semibold">${esc(x.label)}</div><div class="text-[11px] text-on-surface-variant">${esc(x.sub)}</div></div></label>`).join("") : `<div class="text-outline p-2">이력 없음</div>`;
  updSel();
}
function selected(){ return [...document.querySelectorAll(".hist:checked")].map(c => S1[c.dataset.k][+c.dataset.i]); }
function updSel(){ $("selCount").textContent = `선택 ${selected().length}건`; }
function ncrGoStep1(){ $("ncrStep1").classList.remove("hidden"); $("ncrStep2").classList.add("hidden"); $("stepB1").className = "px-1.5 py-0.5 rounded bg-primary text-on-primary font-bold"; $("stepB2").className = "px-1.5 py-0.5 rounded bg-surface-container-high text-on-surface-variant"; }
async function ncrGoStep2(){
  const sel = selected();
  $("ncrStep1").classList.add("hidden"); $("ncrStep2").classList.remove("hidden"); $("stepB2").className = "px-1.5 py-0.5 rounded bg-primary text-on-primary font-bold"; $("stepB1").className = "px-1.5 py-0.5 rounded bg-surface-container-high text-on-surface-variant";
  $("n2eq").textContent = `${EQ.tag} · ${EQ.name || EQ.type} · 재질 ${EQ.material || "—"} · 유체 ${EQ.fluid || "—"} · ${EQ.op_temp || "—"} ${EQ.op_press || ""}`;
  $("n2hist").value = sel.map(s => s.v).join(" / ") || "선택된 이력 없음 (직접 입력 가능)";
  const withText = sel.find(s => s.text) || S1.ecms.find(s => s.bad && s.text);
  if(!$("n2finding").value) $("n2finding").value = withText ? withText.text : "";
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/damage`);
  const c = d.live && d.live.candidates && d.live.candidates[0];
  $("n2dm").innerHTML = c ? `${esc(c.title)} <span class="mono text-[11px] text-outline">${esc(c.id)}</span> <span class="badge ${/높음/.test(c.confidence) ? "b-bad" : /보통/.test(c.confidence) ? "b-warn" : "b-none"}">${esc(c.confidence)}</span>${d.linked.length ? `<div class="text-[11px] text-on-surface-variant mt-0.5">NCR 이력 기구: ${d.linked.slice(0, 2).map(m => esc(m.title)).join(", ")}</div>` : ""}` : `<span class="text-outline">소견 원문이 없어 즉석 판정 없음${d.linked.length ? " · NCR 이력 기구: " + d.linked.slice(0, 2).map(m => esc(m.title)).join(", ") : ""}</span>`;
  $("n2dm").dataset.dm = c ? JSON.stringify({id: c.id, name: c.title}) : "";
}
async function ncrMakeDraft(){
  const finding = $("n2finding").value.trim(); if(!finding){ toast("문제점(검사 소견)을 입력하세요"); return; }
  const r = await fetch("/api/ncr/draft", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({tag: EQ.tag, equipment: EQ.name || EQ.type, material: EQ.material, temperature: EQ.op_temp, pressure: EQ.op_press, service: EQ.fluid, finding, location: $("n2part").value, nde: $("n2nde").value, remark: $("n2hist").value, inspector: $("n2writer").value})});
  const j = await r.json(); if(j.error){ toast(j.error); return; }
  const sec = j.sections || j; const order = ["문제점", "원인", "대책", "조치결과"];
  let text = "";
  if(sec && typeof sec === "object" && order.some(k => sec[k])) text = order.filter(k => sec[k]).map(k => `[${k}]\n${Array.isArray(sec[k]) ? sec[k].join("\n") : sec[k]}`).join("\n\n");
  else if(j.text) text = j.text; else text = JSON.stringify(j, null, 2);
  if(j.codes && j.codes.length) text += `\n\n[인용 코드]\n${j.codes.map(c => typeof c === "string" ? c : (c.id || "") + " " + (c.name_ko || c.clause || "")).join("\n")}`;
  $("n2draftText").value = text; $("n2draft").classList.remove("hidden"); window._draft = j; toast("초안을 생성했습니다 — 검토 후 발행하세요");
}
async function ncrIssue(){
  const finding = $("n2finding").value.trim(); if(!finding){ toast("문제점(검사 소견)을 입력하세요"); return; }
  if(!confirm(`${EQ.tag} 에 NCR 을 발행(업무흐름 등록)합니다. 계속할까요?`)) return;
  const dm = $("n2dm").dataset.dm ? JSON.parse($("n2dm").dataset.dm) : {};
  const draft = window._draft || {}; const sec = draft.sections || {};
  const body = {eq_id: EQ.tag, eq_name: EQ.name || EQ.type, plant: EQ.plant, title: finding.split(/[.\n]/)[0].slice(0, 60), urgency: $("n2urg").value, dm_id: dm.id, dm_name: dm.name, owner: $("n2writer").value,
    codes: (draft.codes || []).map(c => typeof c === "string" ? c : c.id).join(","), sections: {"문제점": finding, "원인": sec["원인"] || "", "대책": sec["대책"] || "", "조치결과": "", "검사구분": $("n2kind").value, "부위": $("n2part").value, "NDE": $("n2nde").value, "유관부서": $("n2dept").value, "이력": $("n2hist").value, "초안": $("n2draftText").value}};
  const r = await fetch("/api/ncr/issue", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); const j = await r.json();
  if(j.error){ toast(j.error); return; } toast(`NCR 발행 완료 (업무흐름 #${j.id}) — NCR 추적 화면에 올라갑니다`); closeModal("ncrModal"); CACHE = {}; loadEquipment(TAG);
}

/* ───── ECMS 일지 / MAPS 기록 ───── */
function openEcmsModal(){ if(!EQ){ toast("설비를 먼저 선택하세요"); return; } openModalEl("ecmsModal"); $("e1eq").textContent = `${EQ.tag} · ${EQ.name || EQ.type} · ${EQ.plant} · 재질 ${EQ.material || "—"} · 유체 ${EQ.fluid || "—"} · ${EQ.op_temp || ""} ${EQ.op_press || ""}`; $("e1date").value = new Date().toISOString().slice(0, 10); }
async function submitEcmsLog(){
  const methods = [...document.querySelectorAll("#e1methods input:checked")].map(c => c.value);
  const body = {eq_id: EQ.tag, eq_name: EQ.name || EQ.type, plant: EQ.plant, insp_date: $("e1date").value, methods, part: $("e1part").value, judgement: $("e1judge").value, finding: $("e1finding").value, inspector: $("e1writer").value, t_now: $("e1tnow").value, t_min: $("e1tmin").value};
  const r = await fetch("/api/ecms/log", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); const j = await r.json();
  if(j.error){ toast(j.error); return; } toast(`점검일지 등록 (검사결과 #${j.result_id})${j.alarm ? " · NCR 발행 알람 생성" : ""}`); closeModal("ecmsModal"); $("e1finding").value = "";
}
function openMapsModal(){ if(!EQ){ toast("설비를 먼저 선택하세요"); return; } openModalEl("mapsModal"); $("m1eq").textContent = `${EQ.tag} · ${EQ.name || EQ.type} · ${EQ.plant}`; $("m1date").value = new Date().toISOString().slice(0, 10); }
async function submitMapsReport(){
  if(!$("m1summary").value.trim()){ toast("검사결과 요약을 입력하세요"); return; }
  const body = {eq_id: EQ.tag, eq_name: EQ.name || EQ.type, plant: EQ.plant, insp_date: $("m1date").value, kind: $("m1kind").value, summary: $("m1summary").value, verdict: $("m1verdict").value, inspector: $("m1writer").value};
  const r = await fetch("/api/maps/report", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); const j = await r.json();
  if(j.error){ toast(j.error); return; } toast(`보고서 기록 등록 (검사결과 #${j.result_id})`); closeModal("mapsModal"); $("m1summary").value = "";
}

/* ───── 시작 ───── */
(function init(){
  const b = document.body; let tag = b.dataset.tag || "";
  if(!tag){ try { tag = localStorage.getItem("fms.lastTag") || ""; } catch(e) {} }
  if(!tag) tag = b.dataset.defaultTag || "";
  if(tag) loadEquipment(tag); else { $("empty").classList.remove("hidden"); $("eqWrap").style.display = "none"; }
})();
