/* FMS 프런트 — 디자인(stitch_ (3)/code.html)의 구조를 그대로 데이터로 채운다. 모든 데이터는 /api/* */
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
/* onclick="fn(${jsarg(v)})" — JSON.stringify 의 "" 가 속성을 끊어 버리므로 반드시 이걸로 감싼다 */
const jsarg = v => esc(JSON.stringify(v ?? ""));
const fmt = n => (n ?? 0).toLocaleString();
const fdate = s => { s = String(s || ""); return /^\d{8}$/.test(s) ? `${s.slice(0,4)}-${s.slice(4,6)}-${s.slice(6,8)}` : s; };
const today = () => new Date().toISOString().slice(0, 10);
const USER = document.body.dataset.user || "", DEPT = document.body.dataset.dept || "";
let TAG = "", EQ = null, CACHE = {};

const VERDICT_KO = {repeat:"동일부위 반복", recur:"재발", open:"진짜 미결", followup:"후속이상", paper:"서류미비 의심"};
const vko = v => VERDICT_KO[v] || v || "";
const isBad = s => /조치필요|이상|불량|미결|재발|반복|open|recur|repeat|발행|임시조치|부분조치/.test(s || "");
const pill = (s, cls) => `<span class="${cls || pillCls(s)} text-[11px] font-mono-tag font-bold px-2 py-0.5 rounded-full whitespace-nowrap">${esc(s)}</span>`;
function pillCls(s){ s = s || ""; if(/조치필요|이상|불량|미결|재발|반복/.test(s)) return "bg-error text-on-error"; if(/주의|경향|후속|임시|부분|발행/.test(s)) return "bg-tertiary-fixed/70 text-on-tertiary-fixed-variant"; if(/양호|정상|완료|합격|적합/.test(s)) return "bg-surface-container-high text-secondary"; return "bg-surface-container text-on-surface-variant"; }
const srcTag = (src, conf) => `<span class="px-1.5 py-0.5 rounded text-[10px] font-mono-tag font-bold ${src === "확정" ? "bg-[#e9fbe9] text-[#1e8c3a]" : "bg-[#fff8e1] text-[#8a6500]"}">${src}${conf ? " · " + esc(conf) : ""}</span>`;
function toast(msg, ms = 2800){ const t = $("toast"); t.textContent = msg; t.classList.remove("hidden"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.add("hidden"), ms); }
async function api(path){ if(CACHE[path]) return CACHE[path]; const r = await fetch(path); const j = await r.json(); if(r.ok) CACHE[path] = j; return j; }
function closeModal(id){ $(id).classList.add("hidden"); document.body.classList.remove("overflow-hidden"); }
function openModalEl(id){ $(id).classList.remove("hidden"); document.body.classList.add("overflow-hidden"); }
document.querySelectorAll(".modal").forEach(m => m.addEventListener("click", e => { if(e.target === m) closeModal(m.id); }));

/* ───── 360 메뉴 ───── */
function toggleNav360(force){ const m = $("nav360Menu"); const open = force !== undefined ? force : m.classList.contains("hidden"); m.classList.toggle("hidden", !open); m.classList.toggle("block", open); }
document.addEventListener("click", e => { if(!e.target.closest("#nav360")) toggleNav360(false); });
document.querySelectorAll("#nav360Menu button, #nav360Menu a").forEach(b => b.addEventListener("click", () => toggleNav360(false)));

/* ───── 검색 ───── */
let sT;
$("q").addEventListener("input", e => { clearTimeout(sT); const q = e.target.value.trim(); if(q.length < 2){ $("sugg").classList.add("hidden"); return; } sT = setTimeout(async () => {
  const rows = await (await fetch("/api/search?q=" + encodeURIComponent(q))).json();
  const box = $("sugg"); box.innerHTML = rows.length ? rows.map(r => `<div data-id="${esc(r.id)}"><span class="font-mono-tag font-bold">${esc(r.id)}</span><span class="text-outline">${esc(r.plant)}</span><span class="text-outline">${esc(r.type)}</span>${r.desc ? `<span class="text-outline truncate max-w-[16rem]" title="${esc(r.desc)}">${esc(r.desc)}</span>` : ""}<span class="ml-auto text-outline">${r.n ? "점검 " + r.n + "건 · " + esc(r.last) : (r.desc !== undefined ? "SAP 마스터" : "")}</span></div>`).join("") : `<div class="text-outline">일치하는 설비가 없습니다</div>`;
  box.classList.remove("hidden"); box.querySelectorAll("div[data-id]").forEach(d => d.onclick = () => { box.classList.add("hidden"); $("q").value = ""; loadEquipment(d.dataset.id); });
}, 250); });
$("q").addEventListener("keydown", e => { if(e.key === "Enter"){ const v = e.target.value.trim(); if(v){ $("sugg").classList.add("hidden"); loadEquipment(v); } } if(e.key === "Escape") $("sugg").classList.add("hidden"); });
document.addEventListener("click", e => { if(!e.target.closest("#sugg") && e.target !== $("q")) $("sugg").classList.add("hidden"); });
$("plantSel").addEventListener("change", e => { if(e.target.value) openCat("equipment", e.target.value); });

/* ───── 탭 ───── */
document.querySelectorAll("#tabs .tabbtn").forEach(b => b.onclick = () => {
  document.querySelectorAll("#tabs .tabbtn").forEach(x => { x.classList.remove("on"); x.classList.add("text-on-surface-variant"); });
  b.classList.add("on"); b.classList.remove("text-on-surface-variant");
  const t = b.dataset.tab;
  document.querySelectorAll("[data-sec]").forEach(sec => { sec.style.display = (t === "all" || sec.dataset.sec.split(" ").includes(t)) ? "" : "none"; });
  const left = $("colLeft"), right = $("colRight");
  const lv = [...left.children].some(c => c.style.display !== "none"), rv = [...right.children].some(c => c.style.display !== "none");
  left.style.display = lv ? "" : "none"; right.style.display = rv ? "" : "none";
  left.className = (lv && !rv) ? "xl:col-span-12 flex flex-col gap-unit-base" : "xl:col-span-5 flex flex-col gap-unit-base";
  right.className = (rv && !lv) ? "xl:col-span-12 flex flex-col gap-unit-base" : "xl:col-span-7 flex flex-col gap-unit-base";
});

/* ───── 설비 로드 ───── */
async function loadEquipment(tag){
  TAG = tag; CACHE = {};
  history.replaceState(null, "", (window.APP_ROOT || "") + "/?tag=" + encodeURIComponent(tag));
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
  $("eqPlant").textContent = e.plant || "—"; $("dockTag").textContent = e.tag + " Quick Actions"; $("synced").textContent = e.synced + " KST";
  $("dockOld").href = "http://localhost:5000/equipment/" + encodeURIComponent(e.tag); $("m1oldLink").href = $("dockOld").href; $("e1photoLink").href = $("dockOld").href;
  $("crumb").innerHTML = `<span class="hover:text-on-surface cursor-pointer text-outline">${esc(e.plant || "공장 미상")}</span><span class="text-outline-variant">/</span><span class="hover:text-on-surface cursor-pointer text-outline">${esc(e.unit || e.plant_raw || "—")}</span><span class="text-outline-variant">/</span><span class="text-on-surface font-bold">${esc(e.tag)}${e.name ? " (" + esc(e.name) + ")" : ""}</span><span class="bg-surface-container px-2 py-0.5 rounded text-[11px] text-on-surface-variant border border-outline-variant/20">TAG: ${esc(e.key)}${e.plant_raw && e.plant_raw !== e.plant ? " · eCMS " + esc(e.plant_raw) : ""}</span>`;
  const meta = [["종류", e.type + (e.type_detail ? " · " + e.type_detail : "")], ["재질", e.material], ["유체", e.fluid], ["운전", [e.op_temp, e.op_press].filter(Boolean).join(" · ")], ["규격", e.size], ["설비등급", e.master && e.master.grade], ["기능위치", e.master && e.master.func_loc], ["제조사", e.master && e.master.maker]].filter(x => x[1]);
  $("eqMeta").innerHTML = meta.map(([k, v]) => `<span>${k}: <strong class="text-on-surface font-semibold">${esc(v)}</strong></span>`).join(`<span class="text-outline-variant">•</span>`) || `<span class="text-outline">설계정보 없음 — 고정기계 이력·equipment.json 에 재질·운전조건이 없는 설비</span>`;
  const t = e.tiles;
  const tile = (title, big, sub, foot, dot) => `<div class="p-2.5 bg-surface-container-lowest border border-outline-variant/30 rounded-lg min-w-0 shadow-sm"><div class="flex items-center justify-between text-[11px] text-outline font-medium"><span class="truncate">${title}</span>${dot}</div><div class="mt-1"><div class="font-mono-tag text-[18px] font-bold leading-tight truncate">${big}</div><div class="text-[11px] font-semibold text-on-surface mt-0.5 truncate">${sub}</div></div><div class="text-[10px] text-outline font-mono-tag mt-1 pt-1 border-t border-outline-variant/20 truncate" title="${esc(foot)}">${esc(foot)}</div></div>`;
  const dot = c => `<span class="w-2 h-2 rounded-full ${c} shrink-0"></span>`, ico = (n, c) => `<span class="material-symbols-outlined text-[15px] ${c}">${n}</span>`;
  $("tiles").innerHTML =
    tile("API 581 3rd Edition RBI", `<span class="text-outline">미연동</span>`, "평가 데이터 없음", "등급 표시 안 함 — RBI 카드에 입력 참고값", dot("bg-outline-variant")) +
    tile("NCR 조치 현황", t.ncr.open ? `미결 <span class="text-error">${t.ncr.open}건</span>` : `<span class="text-on-surface">미결 없음</span>`, `사건 ${t.ncr.total}건 (아카이브 ${t.ncr.total - (t.ncr.live_open || 0)} · 추적 ${t.ncr.live_open || 0})`, t.ncr.headline || "—", dot(t.ncr.open ? "bg-error" : "bg-on-tertiary-fixed-variant")) +
    tile("MAPS 정기보수", t.maps.available ? `${t.maps.n}건` : `<span class="text-outline">미연결</span>`, t.maps.last ? `<span class="text-secondary">${esc(fdate(t.maps.last.date))} ${esc(t.maps.last.group || "")}</span>` : (t.maps.available ? "보고서 없음" : "공유폴더 접근 불가"), t.maps.last ? t.maps.last.title : "", ico("check_circle", "text-secondary")) +
    tile("ECMS 최근측정", esc(t.ecms.date || "—"), `<span class="${isBad(t.ecms.state) ? "text-error" : "text-secondary"}">${esc(t.ecms.state || "기록 없음")}</span> ${esc(t.ecms.item)}`, `총 ${t.ecms.n}건 · 조치필요/이상 ${t.ecms.n_bad}건${t.ecms.last_bad ? " (최근 " + t.ecms.last_bad + ")" : ""}`, ico("update", "text-outline"));
  $("cntEdison").textContent = e.counts.edison; $("cntEcms").textContent = e.counts.ecms; $("cntNcr").textContent = e.counts.ncr_open || e.counts.ncr; $("cntMaps").textContent = e.counts.maps;
  $("ncrBadge").textContent = e.counts.ncr_open ? `진행 ${e.counts.ncr_open}건` : `사건 ${e.counts.ncr}건`;
  $("tabNote").textContent = e.from_ecms ? "eCMS 캐시 연동" : "equipment.json";
}

/* ───── EDISON (디자인: 설계/운전 2단 → 법규 상자 → 도면 3열) ───── */
async function loadEdison(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/edison`);
  $("edisonBadge").textContent = d.source ? `출처: ${d.source}` : "설계정보 없음";
  const v = x => esc(x) || '<span class="text-outline font-normal">—</span>';
  $("edisonBody").innerHTML = `
    <div class="grid grid-cols-2 gap-unit-sm mb-unit-base">
      <div class="p-unit-sm bg-surface-container-low rounded"><span class="text-label-sm font-label-sm text-on-surface-variant block mb-unit-2xs">설계 조건 (Design Cond.)</span><div class="font-mono-tag text-body-sm text-on-surface"><span class="font-bold text-secondary">${v(d.design.pressure)}</span> / <span class="font-bold">${v(d.design.temp)}</span></div><span class="text-[11px] text-outline font-mono-tag">두께 ${v(d.design.thickness)} · 부식여유 ${v(d.design.corr_allow)}</span></div>
      <div class="p-unit-sm bg-surface-container-low rounded"><span class="text-label-sm font-label-sm text-on-surface-variant block mb-unit-2xs">운전 조건 (Operating Cond.)</span><div class="font-mono-tag text-body-sm text-on-surface"><span class="font-bold text-on-surface">${v(d.operating.pressure)}</span> / <span class="font-bold">${v(d.operating.temp)}</span></div><span class="text-[11px] text-outline font-mono-tag">Fluid: ${v(d.operating.fluid)}</span></div>
    </div>
    <div class="bg-surface-container-low rounded p-unit-sm flex flex-col gap-unit-xs mb-unit-base border border-outline-variant/20"><div class="flex items-center justify-between pb-unit-2xs border-b border-outline-variant/20"><div class="flex items-center gap-1 text-label-sm font-label-sm text-on-surface font-bold"><span class="material-symbols-outlined text-[16px] text-secondary">policy</span>재질 및 관련 법규</div><span class="font-mono-tag text-[10px] bg-surface-container px-unit-xs py-unit-2xs rounded text-outline font-semibold">MOC: ${v(d.material)}</span></div>
      <div class="flex flex-wrap gap-1.5 mt-unit-xs">${["산업안전보건법 (PSM)", "고압가스안전관리법", "에너지이용합리화법"].map(l => `<span class="px-2.5 py-1 rounded bg-surface-container-lowest text-on-surface-variant border border-outline-variant/30 text-[11px] font-medium flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-outline-variant"></span>${l} <span class="text-outline font-mono-tag text-[10px]">(미확인)</span></span>`).join("")}</div>
      <div class="text-[10px] text-outline mt-1">적용 법규는 원본에 구조화된 값이 없어 '미확인'으로 둡니다 — NCR Design Data 문장에만 있습니다.</div></div>
    <div><div class="flex items-center justify-between mb-unit-xs"><span class="text-label-md font-label-md text-on-surface">연동 설계도면 (Back_Data/EDISON)</span><a class="text-secondary hover:underline font-label-sm text-label-sm flex items-center gap-1" href="http://localhost:5000/equipment/${encodeURIComponent(TAG)}" target="_blank">전체 도면함 열기 <span class="material-symbols-outlined text-[14px]">open_in_new</span></a></div>
      ${d.drawings.length ? `<div class="grid grid-cols-3 gap-unit-xs">${d.drawings.map(f => `<a href="/edison/${encodeURIComponent(f.filename)}" target="_blank" class="group relative rounded overflow-hidden bg-surface-container-high p-unit-xs cursor-pointer hover:bg-surface-container transition-all block"><div class="w-full h-20 bg-surface-container-lowest rounded flex items-center justify-center overflow-hidden mb-unit-xs"><span class="material-symbols-outlined text-[36px] text-error/80">${f.kind === "PDF" ? "picture_as_pdf" : "draft"}</span></div><div class="font-mono-tag text-[11px] font-bold truncate text-on-surface" title="${esc(f.filename)}">${esc(f.filename.replace(/\.[^.]+$/, ""))}</div><div class="text-[10px] text-on-surface-variant truncate">${f.kind} · ${f.size_kb} KB</div></a>`).join("")}</div>`
        : `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant text-[11px]">이 설비 태그와 이름이 맞는 도면 파일이 없습니다. EDISON DMS 직접 연동은 되어 있지 않습니다.</div>`}
    </div>`;
}

/* ───── Damage Mechanism (디자인: 1순위/2순위 2열 → 관리 Point → 상세보기) ───── */
async function loadDamage(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/damage`);
  const live = d.live && d.live.candidates ? d.live.candidates : [];
  // 카드 2장: 1) NCR 이력 확정 기구 우선, 2) 엔진 즉석 판정 1순위 — 둘 다 없으면 안내
  const cards = [];
  d.linked.slice(0, 2).forEach((m, i) => cards.push({rank: i === 0 ? "1순위 유력" : "2순위 가능", title: m.title, id: m.id, conf: `${m.n_confirmed ? "확정 " + m.n_confirmed : "추정 " + m.n_estimated}건`, confCls: m.n_confirmed ? "text-[#1e8c3a]" : "text-[#8a6500]", desc: `NCR 이력 기준 · ${esc(m.cat)} · 최근 ${esc(m.last)}`, foot: m.events.slice(0, 1).map(e => e.title).join(""), bad: i === 0}));
  if(cards.length < 2 && live.length) cards.push({rank: cards.length ? "엔진 판정" : "엔진 1순위", title: live[0].title, id: live[0].id, conf: `신뢰도 ${live[0].confidence} · ${live[0].score}점`, confCls: /높음/.test(live[0].confidence) ? "text-error" : /보통/.test(live[0].confidence) ? "text-secondary" : "text-outline", desc: live[0].summary || live[0].evidence.join(" · "), foot: `Hard Gate: ${live[0].evidence.filter(e => /온도|재질|게이트/.test(e)).slice(0, 2).join(", ") || "재질·온도 미입력"}`, bad: !cards.length});
  let h = cards.length ? `<div class="grid grid-cols-1 md:grid-cols-2 gap-unit-xs">` + cards.map(c => `<div class="p-unit-sm ${c.bad ? "bg-surface-container-high/50 border-l-2 border-error" : "bg-surface-container-low border-l-2 border-secondary"} rounded flex flex-col justify-between"><div class="flex items-center justify-between gap-2 mb-1"><span class="font-mono-tag text-[11px] ${c.bad ? "bg-error-container text-on-error-container" : "bg-surface-container text-on-surface"} px-2 py-0.5 rounded font-bold shrink-0">${c.rank}</span><span class="font-mono-tag ${c.confCls} font-bold text-[11px] shrink-0 bg-surface-container-lowest px-1.5 py-0.5 rounded border border-outline-variant/30">${esc(c.conf)}</span></div><div class="font-bold text-on-surface text-body-md mt-1">${esc(c.title)} <span class="font-mono-tag text-[11px] text-outline font-normal">§${esc(c.id)}</span></div><p class="text-[11px] text-on-surface-variant leading-snug mt-1 clamp2">${c.desc}</p><div class="mt-unit-2xs text-[10px] text-outline font-mono-tag truncate" title="${esc(c.foot)}">${esc(c.foot)}</div></div>`).join("") + `</div>`
    : `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant">이 설비에 붙은 NCR 손상기구 기록이 없고, 즉석 판정에 쓸 소견 원문도 없습니다.</div>`;
  const others = d.linked.slice(2, 5).map(m => esc(m.title)).join(", ");
  const point = d.linked.length ? `<b class="text-on-surface font-semibold">주요 관리 Point:</b> NCR ${d.linked.reduce((a, m) => a + m.n_confirmed + m.n_estimated, 0)}건에서 <b class="text-error font-semibold">${esc(d.linked[0].title)}</b>${others ? ` 외 ${others}` : ""} — 재발 여부와 eCMS 최근 판정을 함께 볼 것` : (live.length ? `<b class="text-on-surface font-semibold">주요 관리 Point:</b> 즉석 판정 입력 <span class="font-mono-tag">${esc(d.live.source)}</span> — 신뢰도 '낮음' 이하는 참고값` : "");
  h += `<div class="flex flex-col gap-2 pt-unit-xs border-t border-surface-container">${point ? `<div class="flex items-start gap-1.5 w-full text-[11px] text-on-surface-variant bg-surface-container-low/70 p-2 rounded"><span class="material-symbols-outlined text-[15px] text-error shrink-0 mt-0.5">error</span><span class="font-normal leading-snug">${point}</span></div>` : ""}
    ${live.length > 1 ? `<div class="text-[11px] text-on-surface-variant">엔진 후보: ${live.map((c, i) => `${i + 1}. ${esc(c.title)} <span class="text-outline">(${esc(c.confidence)})</span>`).join(" · ")}${d.live.excluded.length ? ` · <span class="text-outline">배제 ${d.live.excluded.map(e => esc(e.title)).join(", ")}</span>` : ""}</div>` : ""}
    <div class="flex items-center justify-end shrink-0"><a class="px-3 py-1.5 bg-surface-container-lowest text-on-surface hover:bg-surface-container rounded border border-outline-variant/40 font-label-sm text-[12px] font-medium flex items-center gap-1.5 shadow-sm transition-all" href="http://localhost:5000/ecms?mode=dm${d.linked.length ? "&dm=" + encodeURIComponent(d.linked[0].id) : ""}" target="_blank" title="손상기구별 설비 목록 (기존 시스템)"><span class="material-symbols-outlined text-[15px] text-secondary">open_in_new</span><span>Damage Mechanism 상세보기</span></a></div></div>`;
  $("dmBody").innerHTML = h;
}

/* ───── RBI (디자인: 5×5 매트릭스 + 진단 항목 — 미연동이라 회색으로) ───── */
async function loadRbi(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/rbi`), i = d.inputs;
  const cells = []; for(let r = 0; r < 5; r++) for(let c = 0; c < 5; c++) cells.push(`<rect fill="#dce9ff" height="46" rx="2" width="46" x="${5 + c * 48}" y="${5 + r * 48}"></rect>`);
  $("rbiBody").innerHTML = `<div class="grid grid-cols-1 md:grid-cols-12 gap-unit-base items-center">
    <div class="md:col-span-6 flex flex-col items-center"><div class="w-full flex items-center justify-between text-label-sm font-label-sm text-outline mb-1"><span>결과영향등급 (CoF: A-E) →</span></div>
      <div class="w-full max-w-[240px] aspect-square bg-surface-container rounded p-unit-xs relative"><svg class="w-full h-full" viewBox="0 0 250 250">${cells.join("")}</svg><div class="absolute inset-0 flex items-center justify-center"><span class="bg-surface-container-lowest/90 text-on-surface-variant text-[11px] font-mono-tag font-bold px-2 py-1 rounded border border-outline-variant/40">평가 미연동</span></div></div>
      <div class="text-[11px] font-mono-tag text-on-surface-variant mt-1 text-center">Current Position: <span class="font-bold text-outline">미평가 (PoF · CoF 없음)</span></div></div>
    <div class="md:col-span-6 flex flex-col gap-unit-xs">
      <div class="p-unit-xs bg-surface-container rounded"><span class="text-label-sm font-label-sm text-on-surface-variant">손상확률 (PoF) — 참고 입력값</span><div class="font-mono-tag text-body-sm font-bold text-on-surface">NCR 사건 ${i.ncr_events}건${i.ncr_open ? ` · <span class="text-error">미결 ${i.ncr_open}</span>` : ""} · eCMS 조치필요/이상 ${i.ecms_bad_count}/${i.ecms_total}</div><p class="text-[11px] text-on-surface-variant leading-tight mt-0.5">손상기구: ${i.mechanisms.length ? i.mechanisms.map(m => esc(m.title) + (m.confirmed ? ` <span class="text-[#1e8c3a] font-bold">확정 ${m.confirmed}</span>` : "") + (m.estimated ? ` <span class="text-[#8a6500]">추정 ${m.estimated}</span>` : "")).join(" · ") : "—"}</p></div>
      <div class="p-unit-xs bg-surface-container rounded"><span class="text-label-sm font-label-sm text-on-surface-variant">결과영향도 (CoF)</span><div class="font-mono-tag text-body-sm font-bold text-outline">산출 안 함</div><p class="text-[11px] text-on-surface-variant leading-tight mt-0.5">보유량·공정 위치·유체 위험도(${esc(i.fluid) || "유체 미상"}) 정보가 필요합니다. ${esc(d.reason)}</p></div>
      <div class="p-unit-xs bg-surface-container-high rounded flex flex-col gap-unit-2xs"><span class="text-label-sm font-label-sm text-secondary font-bold flex items-center gap-1"><span class="material-symbols-outlined text-[15px]">timer</span>검사주기 (업무흐름 계획 기준)</span><div class="font-body-sm text-body-sm text-on-surface font-semibold">차기 검사: <span class="text-on-surface-variant font-mono-tag" id="rbiNext">업무흐름 검사계획 참조</span></div><div class="text-[11px] text-on-surface-variant">API 581 권고 주기는 평가가 연동되면 표시됩니다.</div></div>
      <button disabled class="w-full py-unit-xs bg-surface-container-highest text-on-surface-variant/70 font-label-sm text-label-sm rounded flex items-center justify-center gap-1 cursor-not-allowed" title="RBI 평가 데이터가 없어 비활성"><span class="material-symbols-outlined text-[16px] text-outline">tune</span><span>API 581 변수 시뮬레이션 및 재평가 (미연동)</span></button></div></div>`;
}

/* ───── NCR (디자인: 카드 + 5단계 진행 + 3열 + 발의 푸터) ───── */
const STEPS = ["조치필요 등록", "NCR 발행", "생산/정비 확인 및 협의", "작업진행", "결과확인"];
function stepOf(x){
  if(x.src === "workflow"){ return {"발행": 3, "임시조치": 4, "부분조치": 4, "조치완료": 6}[x.status] || 3; }
  if(x.closed) return 6;
  return {open: 3, recur: 3, repeat: 3, followup: 4, paper: 5}[x.verdictCode] || 3;
}
function progress(step){
  const done = step - 1;                                   // done 단계 수 (6 = 전부 완료)
  const items = STEPS.map((s, i) => { const n = i + 1; if(n < step) return `<span class="text-secondary font-bold flex items-center gap-1"><span class="material-symbols-outlined text-[13px]">check_circle</span>${n}. ${s}</span>`; if(n === step) return `<span class="text-error font-bold flex items-center gap-1 animate-pulse"><span class="material-symbols-outlined text-[13px]">pending</span>${n}. ${s}</span>`; return `<span class="text-outline">${n}. ${s}</span>`; }).join("");
  const bar = STEPS.map((s, i) => { const n = i + 1; const cls = n < step ? "bg-secondary" : n === step ? "bg-error" : "bg-outline-variant opacity-30"; return `<div class="${cls} h-full" style="width:20%"></div>`; }).join("");
  return `<div class="mb-unit-sm bg-surface-container p-unit-xs rounded"><div class="flex items-center justify-between text-label-sm mb-unit-2xs text-on-surface-variant flex-wrap gap-1">${items}</div><div class="w-full bg-surface-container-high h-1.5 rounded-full overflow-hidden flex">${bar}</div></div>`;
}
async function loadNcr(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/ncr`);
  const cards = [];
  d.live.forEach(n => { const s = n.sections || {}; cards.push({src: "workflow", no: n.ncr_no, title: n.title, status: n.status, verdict: "", date: n.issue_date, due: n.due_date, urgency: n.urgency, issue: s["문제점"] || "", cause: (n.dm_name ? `[${n.dm_id}] ${n.dm_name}\n` : "") + (s["원인"] || ""), plan: s["대책"] || "", sub_issue: s["NDE"] || "", sub_cause: s["검사구분"] ? "검사구분 " + s["검사구분"] : "", sub_plan: s["유관부서"] ? "유관부서 " + s["유관부서"] : "", writer: `${n.owner || "—"} | ${n.issue_date || ""}`, works: n.works || [], mechs: [], path: "", result: s["조치결과"] || "", result_sub: n.status === "조치완료" && n.closed_date ? `종결 ${n.closed_date}` : ""}); });
  d.archive.forEach(a => cards.push({src: a.source, no: a.ncr_no, title: a.title, status: a.status, verdictCode: a.verdict, verdict: vko(a.verdict), closed: /조치완료/.test(a.title) || /조치완료/.test(a.status || ""), date: a.date, last: a.last_date, revisions: a.revisions, issue: a.issue, cause: a.cause, plan: a.plan, sub_issue: "", sub_cause: (a.mechanisms || []).map(m => m.title).join(", "), sub_plan: "", writer: a.source === "ecms_hist" ? `eCMS 검사이력 ${a.item || ""}` : `${a.drafter || "—"} ${a.drafted_at || a.last_date || ""}`, works: a.action ? [{log_date: a.last_date || a.date, team: "조치", progress: a.action, note: ""}] : [], mechs: a.mechanisms || [], path: a.source_path, files: a.files || [], phenomenon: a.phenomenon || "", leak: !!a.leak, result: a.result || "", result_sub: [a.status, a.closed_by ? "종결 문서 " + a.closed_by : "", a.followup_n ? "후속 " + a.followup_n + "건" : "", a.last_date && a.last_date !== a.date ? "최근 " + a.last_date : ""].filter(Boolean).join(" · ")}));
  const note = `<div class="text-[11px] text-outline">${d.archive_available ? "아카이브(공유폴더) 연결 — 미결 판정은 미결 NCR 검출 규칙(제목 코어 묶기·eCMS 교차검증)" : "아카이브(공유폴더)에 닿지 않아 NCR 색인(추출본)으로만 표시 — 미결 판정 없음"} · 카드를 누르면 상세가 펼쳐집니다.</div>`;
  NCR_CARDS = cards; NCR_NOTE = note; NCR_SHOWN = NCR_PAGE; renderNcrCards();
}
/* NCR 카드는 설비에 따라 수십 장 — 10장씩 끊고 바로 더보기·전체·접기 */
let NCR_CARDS = [], NCR_NOTE = "", NCR_SHOWN = 5, NCR_HIDE_NODOC = true; const NCR_PAGE = 5;
/* NCR 서식(.docx)이 붙은 문서만 'NCR' 로 센다. 이 시스템에서 발행한 NCR(NCR-YY-NNN)은 서식이 DB 에 있으니 예외.
   AUD-xxxx(아카이브 점검에서 들여온 추적 항목)·eCMS 검사이력·첨부 없는 색인 사건은 숨기고 건수만 보여 준다. */
const hasDocx = c => (c.files || []).some(f => /\.docx?$/i.test(f.original_name || "")) || (c.src === "workflow" && /^NCR-/.test(c.no || ""));
function renderNcrCards(){
  const all = NCR_CARDS, hidden = NCR_HIDE_NODOC ? all.filter(c => !hasDocx(c)) : [];
  const cards = NCR_HIDE_NODOC ? all.filter(hasDocx) : all, n = cards.length;
  const hideBtn = all.some(c => !hasDocx(c)) ? `<button class="px-2 py-0.5 bg-surface-container hover:bg-surface-container-high text-on-surface-variant rounded" onclick="NCR_HIDE_NODOC = !NCR_HIDE_NODOC; NCR_SHOWN = NCR_PAGE; renderNcrCards()">${NCR_HIDE_NODOC ? `서식 없는 기록 ${hidden.length}건 보기` : "서식(docx) 있는 NCR 만"}</button>` : "";
  if(!n){ $("ncrBody").innerHTML = `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant flex items-center justify-between gap-2"><span>${all.length ? "서식(docx)이 붙은 NCR 이 없습니다." : "이 설비의 NCR 기록이 없습니다."}</span>${hideBtn}</div>` + NCR_NOTE; return; }
  const open = cards.filter(c => c.src === "workflow" ? c.status !== "조치완료" : (c.src === "ecms_hist" ? !/완료/.test(c.status || "") : /open|recur|repeat/.test(c.verdictCode || ""))).length;
  const bySrc = {workflow: 0, archive: 0, index: 0, ecms_hist: 0}; cards.forEach(c => { bySrc[c.src] = (bySrc[c.src] || 0) + 1; });
  const shown = Math.min(NCR_SHOWN, n);
  const bar = `<div class="flex items-center justify-between flex-wrap gap-2 px-unit-sm py-unit-xs bg-surface-container-low rounded text-[11px] font-mono-tag"><div class="text-on-surface-variant">NCR <b class="text-on-surface">${n}</b>건 중 <b class="text-on-surface">${shown}</b>건 표시 · 미결 <b class="${open ? "text-error" : "text-on-surface"}">${open}</b>${hidden.length ? ` · 서식 없는 기록 ${hidden.length}건 숨김` : ""}</div><div class="flex items-center gap-1">${hideBtn}${shown < n ? `<button class="px-2 py-0.5 bg-surface-container-high hover:bg-surface-container text-on-surface rounded font-bold" onclick="NCR_SHOWN += NCR_PAGE; renderNcrCards()">${Math.min(NCR_PAGE, n - shown)}건 더 보기</button><button class="px-2 py-0.5 bg-surface-container hover:bg-surface-container-high text-on-surface-variant rounded" onclick="NCR_SHOWN = ${n}; renderNcrCards()">전체 ${n}건</button>` : ""}${NCR_SHOWN > NCR_PAGE ? `<button class="px-2 py-0.5 bg-surface-container hover:bg-surface-container-high text-on-surface-variant rounded" onclick="NCR_SHOWN = NCR_PAGE; renderNcrCards(); document.querySelector('[data-sec=ncr]').scrollIntoView({block:'start'})">접기</button>` : ""}</div></div>`;
  $("ncrBody").innerHTML = bar + cards.slice(0, shown).map(ncrCard).join("") + (shown < n ? bar : "") + NCR_NOTE;
  $("ncrBody").querySelectorAll(".ncrcard").forEach(c => c.querySelector(".ncrhead").onclick = () => { c.querySelectorAll(".ncrdet").forEach(x => x.classList.toggle("hidden")); c.querySelector(".chev").classList.toggle("rotate-180"); });
}
/* NCR 본문은 줄바꿈 없이 한 덩어리로 들어오는 경우가 많다(.mht 추출분 44%). 결재 문서의 관행대로
   □·■·※(대항목), -·•··(세부), 1. 1) (1) 가.(번호), [소제목] 앞에서 끊어 항목으로 만든다. */
function splitItems(v){ let s = String(v || "").replace(/\r/g, "").replace(/[ \t\u00a0]+/g, " ");
  s = s.replace(/\s*(?=\[[^\]\n]{2,40}\])/g, "\n")                       // [북쪽 수직구간 점검 및 보수대책]
       .replace(/\s+(?=[□■○●◎◇◆※]\)?\s*\S)/g, "\n")                    // □ ■ ※ ('□)' 오타 포함)
       .replace(/\s+(?=[-–•▪·ㆍ]\s*\S)/g, "\n")                           // - • ·
       .replace(/(?<![\d.])\s+(?=\(?\d{1,2}[.)]\s)/g, "\n")              // 1. 1) (1) — '2025. 08.' 같은 날짜는 제외
       .replace(/\s+(?=[가나다라마바사아자차카타파하][.)]\s)/g, "\n");        // 가. 나)
  return s.split(/\n+/).map(x => x.trim()).filter(x => x.length > 1); }
function fmtBody(items){ if(typeof items === "string") items = splitItems(items); if(!items.length) return "";
  return `<div class="space-y-0.5">` + items.map(x => {
    if(/^\[[^\]]+\]$/.test(x)) return `<div class="font-bold text-on-surface mt-1">${esc(x.slice(1, -1))}</div>`;
    const h = x.match(/^\[([^\]]{1,20})\]\s*(.+)$/); if(h) return `<div class="mt-1"><span class="font-bold text-on-surface">${esc(h[1])}</span> <span class="font-semibold text-on-surface">${esc(h[2])}</span></div>`;   // '[문제점2] Arch Sec. 내화물 손상' — 조치결과 안의 문제점별 소제목
    if(/^[□■○●◎◇◆※]/.test(x)) return `<div class="flex gap-1"><span class="text-secondary shrink-0">▪</span><span>${esc(x.replace(/^[□■○●◎◇◆※]\)?\s*/, ""))}</span></div>`;
    if(/^[-–•▪·ㆍ]/.test(x)) return `<div class="flex gap-1 pl-3"><span class="text-outline shrink-0">–</span><span>${esc(x.replace(/^[-–•▪·ㆍ]\s*/, ""))}</span></div>`;
    const m = x.match(/^(\(?\d{1,2}[.)]|[가-하][.)])\s*(.*)$/); if(m) return `<div class="flex gap-1"><span class="text-on-surface-variant shrink-0 font-mono-tag">${esc(m[1])}</span><span>${esc(m[2])}</span></div>`;
    return `<div>${esc(x)}</div>`; }).join("") + `</div>`; }
/* 한 줄 요약 — 머리말·글머리표를 걷어낸 첫 실제 문장, 최대 110자 */
function brief(v){ const lines = splitItems(v).map(s => s.replace(/^\s*(\[[^\]]*\]|[□■○●◎◇◆※]\)?|[-–•▪·ㆍ]|\(?\d{1,2}[.)]|[가-하][.)])\s*/, "").trim()).filter(s => s.length > 3);
  if(!lines.length) return ""; let s = lines.find(x => x.length >= 15) || lines[0];   // '제목건 첨부와 같이' 같은 머리말보다 실제 문장을
  return s.length > 110 ? s.slice(0, 108) + "…" : s; }
function toggleCell(b){ const box = b.closest("div.p-unit-xs"); const full = box.querySelector(".cellfull"), br = box.querySelector(".cellbrief"); const open = full.classList.toggle("hidden"); br.classList.toggle("hidden", !open); b.textContent = open ? b.textContent.replace("접기", "펼치기") : b.textContent.replace("펼치기", "접기"); }
function ncrCard(x){
  const step = stepOf(x), open = step < 6, st = x.verdict || x.status || (x.closed ? "조치완료" : "");
  const noCls = open && x.src !== "index" ? "text-error bg-error-container/40" : "text-secondary bg-surface-container-high";
  const cell = (k, v, sub, c, ic, empty) => { const items = splitItems(v), s = brief(v), long = items.length > 1 || (v || "").trim().length > s.length;
    return `<div class="p-unit-xs bg-surface-container-lowest rounded border border-outline-variant/20"><div class="flex items-center gap-1 text-[11px] ${c} font-bold mb-0.5"><span class="material-symbols-outlined text-[14px]">${ic}</span>${k}${long ? `<button class="ml-auto text-[10px] font-normal text-secondary underline" onclick="toggleCell(this)">펼치기 (${items.length}항목)</button>` : ""}</div><p class="text-[12px] text-on-surface leading-snug cellbrief">${esc(s) || `<span class="text-outline">${esc(empty || "본문 없음")}</span>`}</p>${long ? `<div class="text-[12px] text-on-surface leading-snug cellfull hidden">${fmtBody(items)}</div>` : ""}${sub ? `<div class="mt-1 font-mono-tag text-[11px] text-outline truncate">${esc(sub)}</div>` : ""}</div>`; };
  return `<div class="ncrcard group bg-surface-container-low/70 hover:bg-surface-container-low rounded-lg border border-outline-variant/40 p-unit-sm transition-all">
    <div class="ncrhead flex items-center justify-between gap-2 flex-wrap mb-unit-xs cursor-pointer"><div class="flex items-center gap-2 flex-wrap"><span class="font-mono-tag text-[13px] font-bold ${noCls} px-2 py-0.5 rounded">${esc(x.no || "NCR")}</span><span class="font-semibold text-on-surface text-body-sm">${esc(x.title)}</span>${st ? pill(st) : ""}${x.urgency ? pill(x.urgency, "bg-surface-container text-on-surface") : ""}</div><div class="flex items-center gap-2 font-mono-tag text-[11px] text-on-surface-variant"><span>발행: ${esc(x.date || "—")}${x.last && x.last !== x.date ? " ~ " + esc(x.last) : ""}</span>${x.due ? `<span class="${x.due < today() && open ? "text-error font-bold" : "text-secondary font-semibold"}">기한 ${esc(x.due)}</span>` : ""}${x.revisions > 1 ? `<span class="text-outline">문서 ${x.revisions}</span>` : ""}<span class="chev material-symbols-outlined text-outline text-[18px] transition-transform">expand_more</span></div></div>
    <div class="ncrdet hidden">${progress(step)}</div>
    <div class="ncrdet hidden grid grid-cols-1 md:grid-cols-2 gap-unit-xs mb-unit-xs">${cell("문제점", x.issue, x.sub_issue, "text-error", "priority_high")}${cell("원인분석 (API 571)", x.cause, x.sub_cause, "text-on-tertiary-container", "search_insights")}${cell("보수대책 (Action Plan)", x.plan, x.sub_plan, "text-secondary", "build_circle")}${cell("보수현황 (조치결과)", x.result, x.result_sub, open ? "text-on-tertiary-container" : "text-secondary", open ? "pending_actions" : "task_alt", open ? "조치결과 기록 없음 — 미결" : "조치결과 기록 없음")}</div>
    ${x.mechs.length ? `<div class="ncrdet hidden text-[11px] mb-1">손상기구: ${x.mechs.map(m => srcTag(m.source, m.conf) + " " + esc(m.title)).join(" · ")}</div>` : ""}
    ${x.works.length ? `<div class="ncrdet hidden text-[11px] mb-1"><b>작업현황</b> ${x.works.map(w => `${esc(w.log_date)} ${esc(w.team)} ${esc(w.progress)}${w.note ? " — " + esc(w.note) : ""}`).join(" · ")}</div>` : ""}
    <div class="ncrdet hidden flex items-center justify-between pt-unit-2xs border-t border-outline-variant/20 text-[11px] font-mono-tag"><span class="text-on-surface-variant">발의: ${esc(x.writer)} · ${x.src === "workflow" ? "업무흐름 추적" : x.src === "archive" ? "NCR 아카이브" : x.src === "ecms_hist" ? "eCMS 고정기계 검사이력" + (x.phenomenon ? " · " + esc(x.phenomenon) : "") + (x.leak ? " · 누출" : "") : "NCR 색인"}</span><div class="flex items-center gap-unit-xs">${ncrFileBtns(x)}${x.src === "workflow" && open ? `<a class="px-2 py-0.5 bg-primary hover:bg-primary-container text-on-primary rounded text-[11px] font-bold flex items-center gap-1" href="http://localhost:5000/ncrboard" target="_blank"><span class="material-symbols-outlined text-[13px]">send</span>상태 갱신 (NCR 추적)</a>` : ""}</div></div></div>`;
}
/* eCMS 점검 사진 — 수집해둔 건은 실제 썸네일, 아닌 건은 이름 타일만.
   접힌 칸 안의 이미지는 브라우저가 lazy 로 영영 안 받으므로 펼칠 때 src 를 채운다 */
function loadPhotos(scope){ (scope || document).querySelectorAll("img[data-ph]").forEach(i => { i.src = i.dataset.ph; delete i.dataset.ph; });
  (scope || document).querySelectorAll("[data-photodir]").forEach(async box => { const dir = box.dataset.photodir; delete box.dataset.photodir;
    const body = box.closest(".det")?.querySelector(".ecmsbody");
    try { const j = await (await fetch((window.APP_ROOT || "") + "/api/ecms/collected?dir=" + encodeURIComponent(dir))).json();
      box.innerHTML = ((j.photos || []).length ? photoGrid(j.photos) + `<div class="text-[10px] text-outline mt-1">수집본 사진 ${j.photos.length}장 — 클릭하면 원본 (부서 공유폴더)</div>` : "")
        + fileBtns(j.files || [])
        + (!(j.photos || []).length && !(j.files || []).length ? `<div class="text-[10px] text-outline">수집 폴더에 사진·첨부가 없습니다</div>` : "");
      if(body && body.dataset.filled !== "1"){ body.dataset.filled = "1";
        if(j.body){ body.textContent = "“" + j.body + "”"; body.classList.remove("text-on-surface-variant"); body.classList.add("text-on-surface");
          body.insertAdjacentHTML("afterend", `<div class="text-[10px] text-outline mt-0.5">본문 출처: eCMS 성적서 수집본(상세분석내용)</div>`); }
        else { body.textContent = "성적서 소견 본문 미추출 — 수집본에 상세분석내용이 없습니다"; } }
      loadPhotos(box);
    } catch(e){ box.innerHTML = `<div class="text-[10px] text-error">수집본을 못 읽었습니다 — ${esc(e)}</div>`;
      if(body && body.dataset.filled !== "1"){ body.dataset.filled = "1"; body.textContent = "성적서 소견 본문을 못 읽었습니다"; } } }); }
/* 건별 첨부 — 성적서 PDF·점검 기록표 등. 누르면 내려받는다 */
function fileIcon(e){ return e === "pdf" ? "picture_as_pdf" : /^(xls|xlsx|csv)$/.test(e) ? "table" : /^(doc|docx|hwp|hwpx)$/.test(e) ? "description" : /^(html|mht|md|txt)$/.test(e) ? "article" : e === "zip" ? "folder_zip" : "attach_file";
}
function fileBtns(list){
  if(!list.length) return "";
  return `<div class="flex flex-wrap items-center gap-unit-xs mt-unit-xs">${list.map(f => `<a href="${(window.APP_ROOT || "") + "/ecms/file?p=" + encodeURIComponent(f.p) + "&name=" + encodeURIComponent(f.file)}" download="${esc(f.file)}" title="${esc(f.file)} · ${f.kb}KB" class="px-2 py-0.5 bg-surface-container-high hover:bg-surface-container text-on-surface rounded text-[11px] font-medium inline-flex items-center gap-1"><span class="material-symbols-outlined text-[13px] ${f.ext === "pdf" ? "text-error" : "text-secondary"}">${fileIcon(f.ext)}</span>${esc(f.name.length > 28 ? f.name.slice(0, 28) + "…" : f.name)}<span class="text-outline">${f.kb}KB</span></a>`).join("")}</div>`;
}
function photoGrid(list){ return `<div class="grid grid-cols-3 gap-unit-xs mt-unit-xs">${list.slice(0, 9).map(f => `<a href="${photoUrl(f.p)}" target="_blank" rel="noopener" title="${esc(f.name)}" class="relative block rounded overflow-hidden bg-surface-container-high h-24 group/ph"><img data-ph="${photoUrl(f.p)}" alt="${esc(f.name)}" class="w-full h-full object-cover bg-surface-container-highest transition-transform group-hover/ph:scale-105"><span class="absolute inset-x-0 bottom-0 bg-surface-container-highest/80 text-on-surface text-[10px] font-mono-tag px-1 py-0.5 truncate">${esc(f.name)}</span></a>`).join("")}</div>`; }
/* eCMS 점검 사진 — 수집해둔 건은 실제 썸네일, 아닌 건은 이름 타일만 */
function photoUrl(p){ return (window.APP_ROOT || "") + "/ecms/photo?p=" + encodeURIComponent(p); }
function photoTiles(r){
  const ph = r.photos || [];
  /* 공유폴더 수집본이 있으면 그쪽이 본진 — 사진과 소견 원문을 함께 받아온다 */
  if(r.photo_dir) return `<div data-photodir="${esc(r.photo_dir)}" class="mt-unit-xs text-[10px] text-outline">수집본을 불러오는 중…</div>`;
  if(ph.length) return photoGrid(ph) + `<div class="text-[10px] text-outline mt-1">수집본 사진 ${ph.length}장${ph.length > 9 ? " (9장 표시)" : ""} — 클릭하면 원본</div>`;
  if(!r.attachments.length) return "";
  return `<div class="grid grid-cols-3 gap-unit-xs mt-unit-xs">${r.attachments.slice(0, 3).map(a => `<div class="relative rounded overflow-hidden bg-surface-container-high h-16 flex flex-col items-center justify-center text-[10px] text-on-surface-variant font-mono-tag p-1 text-center"><span class="material-symbols-outlined text-[22px] text-outline">image</span><span class="truncate w-full" title="${esc(a)}">${esc(a)}</span></div>`).join("")}</div><div class="text-[10px] text-outline mt-1">사진 ${r.attachments.length}장 — 실물은 아직 안 받았습니다 (이름만 표시)</div>`;
}
/* NCR 원문 버튼 — 첨부가 있으면 파일별로, 없으면 문서 폴더를 탐색기로 */
function ncrFileBtns(x){
  const cls = "px-2 py-0.5 bg-surface-container-highest hover:bg-surface-container text-on-surface rounded text-[11px] font-medium inline-flex items-center gap-1";
  const ico = n => /\.pdf$/i.test(n) ? "picture_as_pdf" : /\.(docx?|hwp|mht|html?)$/i.test(n) ? "description" : /\.(jpe?g|png|gif|bmp)$/i.test(n) ? "image" : "attach_file";
  const files = (x.files || []).slice(0, 6);
  if(files.length) return files.map(f => `<button class="${cls}" title="${esc(f.original_name)}" onclick="openPath('ncr', ${jsarg(f.relative_path)})"><span class="material-symbols-outlined text-[13px]">${ico(f.original_name || "")}</span>${esc((f.original_name || "").replace(/^\d+_/, "").replace(/\.[^.]+$/, "").slice(0, 18))}</button>`).join("")
    + ((x.files || []).length > files.length ? `<button class="${cls}" onclick="openPath('ncr', ${jsarg(x.path)})"><span class="material-symbols-outlined text-[13px]">folder_open</span>외 ${(x.files || []).length - files.length}개</button>` : "");
  return x.path ? `<button class="${cls}" onclick="openPath('ncr', ${jsarg(x.path)})"><span class="material-symbols-outlined text-[13px]">folder_open</span>NCR 원문 폴더</button>` : "";
}
async function openPath(source, path){ const r = await fetch((window.APP_ROOT || "") + `/open?source=${source}&path=${encodeURIComponent(path)}`); const j = await r.json(); toast(j.ok ? "탐색기에서 열었습니다" : (j.error || "열 수 없습니다")); }

/* ───── ECMS (디자인: 세로 타임라인, 점·배지·인용문·사진칸·푸터) ───── */
let ECMS_ALL = [], ECMS_ST = [], ECMS_META = {}, ECMS_SHOWN = 6;
async function loadEcms(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/ecms`);
  if(!d.available){ $("ecmsBody").innerHTML = `<div class="text-on-surface-variant">eCMS 캐시가 없습니다.</div>`; return; }
  ECMS_ALL = d.rows; ECMS_ST = d.stationary; ECMS_META = d.meta || {}; ECMS_SHOWN = 6; renderEcms();
}
/* 데이터 출처 한 줄 — 스냅샷(캐시) 최신일과, 있으면 Databricks 라이브 증분의 최신일·갱신 시각 */
function ecmsSourceLine(){
  const m = ECMS_META || {}, lv = m.live;
  const snap = m.date_max ? `스냅샷 ~${esc(m.date_max)}` : "";
  if(!lv || !lv.available) return snap ? `<div class="text-[11px] text-on-surface-variant font-mono-tag mb-unit-xs">${snap}${lv && lv.error ? ` · <span class="text-outline">라이브 미연결</span>` : ""}</div>` : "";
  const ok = !!lv.last_ok, when = lv.last_ok ? String(lv.last_ok).slice(5, 16).replace("T", " ") : "";
  return `<div class="text-[11px] font-mono-tag mb-unit-xs flex items-center gap-2 flex-wrap"><span class="text-on-surface-variant">${snap}</span>
    <span class="${ok ? "src-ok" : "src-warn"} px-1.5 py-0.5 rounded font-bold">${ok ? `라이브 ~${esc(lv.latest_date || lv.snapshot_max || "")} · ${fmt(lv.rows)}행 추가` : "라이브 대기"}</span>
    ${when ? `<span class="text-outline">갱신 ${esc(when)}</span>` : ""}${lv.error ? `<span class="text-error">${esc(String(lv.error).slice(0, 80))}</span>` : ""}
    <button type="button" onclick="refreshEcmsLive()" class="text-secondary underline">지금 갱신</button></div>`;
}
async function refreshEcmsLive(){ toast("Databricks 에서 eCMS 증분을 받는 중…"); const r = await fetch((window.APP_ROOT || "") + "/api/ecms/refresh", {method: "POST"}); const j = await r.json();
  if(j.error){ toast(j.error, 4000); return; } toast(j.error ? j.error : `갱신 완료 — 라이브 ~${j.latest_date || "-"} (${fmt(j.rows)}행)`); CACHE = {}; loadEquipment(TAG); }
/* 성적서 PDF 본문을 서버가 Databricks(read_files + ai_parse_document) 로 지금 뽑는다 — 결과는 앱 DB 에 캐시 */
async function fetchReportText(btn){ const rf = btn.dataset.rf; btn.disabled = true; btn.textContent = "성적서 본문을 읽는 중…";
  try { const r = await fetch((window.APP_ROOT || "") + "/api/ecms/report_text", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({report_file: rf})}); const j = await r.json();
    if(!j.ok){ btn.textContent = "가져오기 실패 — " + (j.error || r.status); btn.classList.add("text-error"); btn.disabled = false; return; }
    const row = ECMS_ALL.find(x => x.report_file === rf); if(row){ row.text = j.body; row.text_source = "local"; row.can_fetch = false; }
    CACHE = {}; renderEcms(); toast("성적서 본문을 가져왔습니다");
  } catch(e){ btn.textContent = "가져오기 실패 — " + e; btn.disabled = false; } }
function renderEcms(){
  const rows = ECMS_ALL.slice(0, ECMS_SHOWN);
  let h = ecmsSourceLine() + `<div class="relative pl-6 flex flex-col gap-unit-md mb-unit-base"><div class="absolute left-2.5 top-2 bottom-2 w-0.5 bg-surface-container-highest"></div>` +
    rows.map(r => { const bad = isBad(r.state); return `<div class="ecmsrow group relative flex flex-col p-unit-xs rounded-lg hover:bg-surface-container-low/80 border border-transparent hover:border-outline-variant/30 transition-all cursor-pointer"><div class="absolute -left-[23px] top-2 w-3.5 h-3.5 rounded-full ${bad ? "bg-error ring-4 ring-error-container" : "bg-secondary ring-4 ring-surface-container"}"></div>
      <div class="flex items-center justify-between gap-2 flex-wrap"><div class="flex items-center gap-unit-xs flex-wrap"><span class="font-mono-tag font-bold text-on-surface text-body-sm">${esc(r.date)}</span><span class="${bad ? "bg-error-container text-on-error-container" : "bg-surface-container-high text-on-surface"} font-label-sm text-label-sm px-unit-xs py-unit-2xs rounded font-bold">${esc(r.state)}</span><span class="font-label-sm text-label-sm text-on-surface font-semibold">${esc(r.item)}${r.check_type ? ` <span class="text-outline font-normal">(${esc(r.check_type)})</span>` : ""}</span>${r.text ? `<span class="material-symbols-outlined text-[14px] text-secondary" title="성적서 소견 본문 있음">description</span>` : ""}</div><div class="flex items-center gap-2"><span class="font-mono-tag text-label-sm text-outline">검사원: ${esc(r.checker) || "—"}</span><span class="chev material-symbols-outlined text-outline text-[18px] transition-transform">expand_more</span></div></div>
      <div class="det hidden mt-unit-xs">${r.position ? `<div class="text-[11px] text-on-surface-variant mb-1">위치: ${esc(r.position)}</div>` : ""}<p class="ecmsbody text-body-sm ${r.text ? "text-on-surface" : "text-on-surface-variant"} bg-surface-container-low p-unit-xs rounded leading-relaxed whitespace-pre-line">${r.text ? "“" + esc(r.text) + "”" : r.photo_dir ? "성적서 소견 원문을 불러오는 중…" : "성적서 소견 본문 미추출" + (r.report_file ? " — 성적서 PDF 있음 (수집 전)" : " — 성적서 없음")}</p>
        ${r.can_fetch ? `<button type="button" class="mt-1 text-[11px] text-secondary underline" data-rf="${esc(r.report_file)}" onclick="fetchReportText(this)">성적서 본문 보기 (로컬 수집본)</button>` : ""}${r.text && (r.text_source === "local" || r.text_source === "collected") ? `<div class="text-[10px] text-outline mt-0.5">본문 출처: eCMS 성적서 수집본(상세분석내용)</div>` : ""}
        ${photoTiles(r)}
        <div class="flex items-center justify-between pt-unit-xs mt-unit-xs border-t border-outline-variant/20 text-[11px] font-mono-tag"><span class="text-on-surface-variant">조치결과: ${esc(r.action) || "—"} · ${esc(r.plan)} · ${esc(r.plant)}</span><div class="flex items-center gap-unit-xs">${r.report_file ? `<span class="px-2 py-0.5 bg-surface-container-high text-on-surface-variant rounded text-[11px] font-medium flex items-center gap-1" title="${esc(r.report_file)}"><span class="material-symbols-outlined text-[13px]">picture_as_pdf</span>성적서 PDF (볼륨)</span>` : ""}<a class="px-2 py-0.5 bg-surface-container-high hover:bg-surface-container text-secondary rounded text-[11px] font-bold flex items-center gap-1" href="http://localhost:5000/equipment/${encodeURIComponent(TAG)}" target="_blank"><span class="material-symbols-outlined text-[13px]">visibility</span>점검 기록표</a></div></div></div></div>`; }).join("") + `</div>`;
  if(ECMS_ALL.length > ECMS_SHOWN) h += `<div class="flex justify-center"><button onclick="ECMS_SHOWN += 20; renderEcms()" class="text-secondary hover:underline font-label-sm text-label-sm flex items-center gap-1"><span>ECMS 이전 일별검사 ${ECMS_ALL.length - ECMS_SHOWN}건 더보기</span><span class="material-symbols-outlined text-[15px]">keyboard_arrow_down</span></button></div>`;
  /* eCMS '고정기계 검사이력'(문제점·원인·대책)은 NCR 조치현황 탭의 카드로 옮겼다 — 같은 사건이 두 군데 보이던 것 */
  $("ecmsBody").innerHTML = h;
  $("ecmsBody").querySelectorAll(".ecmsrow").forEach(r => r.onclick = e => { if(e.target.closest("a")) return; r.querySelector(".det").classList.toggle("hidden"); r.querySelector(".chev").classList.toggle("rotate-180"); loadPhotos(r); });
}

/* ───── MAPS (디자인: 표 5열 + 하단 바) ───── */
async function loadMaps(){
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/maps`);
  if(!d.available){ $("mapsBody").innerHTML = `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant">MAPS 공유폴더(\\\\daesan …)에 지금 접근할 수 없습니다.</div>`; return; }
  if(!d.rows.length){ $("mapsBody").innerHTML = `<div class="p-unit-sm bg-surface-container-low rounded text-on-surface-variant">MAPS 검사보고서가 없습니다.</div>`; return; }
  const sumCell = f => { const s = f.summary; if(!s) return `<span class="text-outline">요약 없음</span>`; if(s.err) return `<span class="text-error" title="${esc(s.err)}">추출 실패</span>`;
    const head = Object.entries(s.head || {}).filter(([k]) => /date|inspector|검사일|검사자/i.test(k)).map(([k, v]) => `${esc(k)}: ${esc(v)}`).join(" · ");
    const rows = (s.rows || []).filter(([k, v]) => v && !/^N\/?A$/i.test(v)).slice(0, 5);
    return (s.title ? `<div class="font-semibold text-on-surface">${esc(s.title)}</div>` : "") + (head ? `<div class="text-[10px] text-outline font-mono-tag">${head}</div>` : "")
      + (rows.length ? `<ul class="mt-0.5 space-y-0.5">${rows.map(([k, v]) => `<li><b class="text-on-surface">${esc(k)}</b> ${esc(v)}</li>`).join("")}</ul>` : `<div class="text-outline">요약 표 없음 · 본문 ${fmt(s.chars)}자</div>`); };
  $("mapsBody").innerHTML = `<div class="overflow-x-auto"><table class="w-full text-left font-body-sm text-body-sm"><thead><tr class="bg-surface-container text-on-surface-variant font-label-sm text-label-sm uppercase"><th class="py-unit-xs px-unit-sm whitespace-nowrap">검사일 · 구분</th><th class="py-unit-xs px-unit-sm">보고서</th><th class="py-unit-xs px-unit-sm whitespace-nowrap">검사항목 · 방법</th><th class="py-unit-xs px-unit-sm whitespace-nowrap">판정 · 조치</th><th class="py-unit-xs px-unit-sm w-[38%]">보고서 요약 (docx)</th><th class="py-unit-xs px-unit-sm text-right">원문</th></tr></thead><tbody class="divide-y divide-surface-container-low align-top">` +
    d.rows.map(r => `<tr class="hover:bg-surface-container-low/70 transition-colors"><td class="py-unit-sm px-unit-sm font-mono-tag whitespace-nowrap"><b class="text-on-surface">${esc(fdate(r.date))}</b><div class="text-[10px] text-outline">${esc(r.group || "—")}${r.period ? " · " + esc(r.period) : ""}</div></td><td class="py-unit-sm px-unit-sm"><div class="font-semibold text-on-surface">${esc(r.purpose || r.item || "—")}</div><div class="text-[11px] text-outline font-mono-tag">${esc(r.team || "")} · ${esc(r.insnr)}${r.kind ? " · " + esc(r.kind) : ""}</div></td><td class="py-unit-sm px-unit-sm text-on-surface-variant whitespace-nowrap">${esc(r.item || "—")}${r.method ? `<div class="text-[10px] text-outline">${esc(r.method.replace(/\|/g, " · "))}</div>` : ""}</td><td class="py-unit-sm px-unit-sm whitespace-nowrap">${r.finding ? pill(r.finding, /있음/.test(r.finding) ? "bg-error-container text-on-error-container" : "bg-surface-container-high text-secondary") : `<span class="text-outline">—</span>`}${r.status ? `<div class="mt-0.5">${pill(r.status)}</div>` : ""}${r.repair ? `<div class="text-[10px] text-outline mt-0.5">${esc(r.repair)}</div>` : ""}${r.next ? `<div class="text-[10px] text-outline">차기 ${esc(r.next)}</div>` : ""}</td><td class="py-unit-sm px-unit-sm text-[11px] leading-snug">${r.files.filter(f => /\.docx?$/i.test(f.original_name || "")).map(sumCell).join("<hr class='my-1 border-outline-variant/30'>") || `<span class="text-outline">docx 없음</span>`}</td><td class="py-unit-sm px-unit-sm text-right whitespace-nowrap">${r.files.map(f => `<button class="p-unit-2xs bg-surface-container hover:bg-surface-container-high text-on-surface rounded inline-flex items-center gap-1 text-[11px] font-mono-tag ml-1" title="${esc(f.original_name)}" onclick="openPath('maps', ${jsarg(f.relative_path)})"><span class="material-symbols-outlined text-[15px] ${/\.pdf$/i.test(f.original_name) ? "text-error" : "text-secondary"}">${/\.pdf$/i.test(f.original_name) ? "picture_as_pdf" : "description"}</span><span>${esc((f.original_name || "").replace(/\.[^.]+$/, "").slice(0, 14))}</span></button>`).join("") || '<span class="text-outline">—</span>'}</td></tr>`).join("") + `</tbody></table></div>
    <div class="flex items-center justify-between flex-wrap gap-2 mt-unit-sm pt-unit-xs bg-surface-container-low px-unit-sm py-unit-xs rounded"><div class="text-[11px] text-on-surface-variant font-mono-tag">MAPS 아카이브 ${d.total}건 · 원문은 이 PC 에서 열립니다 (부서 공유폴더)${d.pending ? ` · 요약 미추출 ${d.pending}건` : ""}</div><div class="flex items-center gap-1">${d.pending ? `<button id="mapsExtract" class="px-unit-sm py-unit-2xs bg-primary hover:bg-primary-container text-on-primary rounded text-label-sm font-label-sm flex items-center gap-1" onclick="extractMaps(this)"><span class="material-symbols-outlined text-[15px]">manage_search</span><span>보고서 요약 뽑기 (Word, 건당 10~40초)</span></button>` : ""}<a class="px-unit-sm py-unit-2xs bg-surface-container-lowest hover:bg-surface-container text-on-surface rounded text-label-sm font-label-sm flex items-center gap-1 shadow-sm" href="http://localhost:5000/search?q=${encodeURIComponent(TAG)}" target="_blank"><span class="material-symbols-outlined text-[15px]">file_download</span><span>통합검색에서 전체 보기</span></a></div></div>`;
}
/* 이 설비의 MAPS 보고서 docx 본문을 서버가 Word 로 지금 뽑는다 — DRM 복호화가 직렬이라 느리다 */
async function extractMaps(btn){ btn.disabled = true; btn.querySelector("span:last-child").textContent = "Word 로 읽는 중… (건당 10~40초)";
  try { const r = await fetch("/api/maps/extract", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({tag: TAG})}); const j = await r.json();
    if(j.error){ toast(j.error, 5000); btn.disabled = false; btn.querySelector("span:last-child").textContent = "다시 시도"; return; }
    toast("보고서 요약을 뽑았습니다 — " + (j.log || "")); CACHE = {}; loadMaps();
  } catch(e){ toast("추출 실패 — " + e, 5000); btn.disabled = false; } }

/* ───── 요약창 (디자인: 헤더 아이콘·배지·부제 + 3탭 + 절) ───── */
async function openCat(kind, plant){
  openModalEl("catModal");
  document.querySelectorAll("#catTabs button").forEach(b => { const on = b.dataset.cat === kind; b.className = "px-2.5 py-1 rounded-md text-[11px] " + (on ? "font-bold bg-primary text-on-primary shadow-sm" : "font-medium text-on-surface-variant hover:text-on-surface"); b.onclick = () => openCat(b.dataset.cat); });
  const meta = {equipment: ["layers", "[설비 현황] 상세 종합 대시보드", "고정장치 360 통합 데이터베이스 · eCMS 캐시 연동", "bg-surface-container-high text-secondary"], task: ["assignment_turned_in", "[업무 현황] 검사계획 및 NCR 관리 브리핑", "업무흐름 DB(inspection.db) · 기존 시스템과 같은 데이터", "bg-error-container/50 text-error"], ai: ["smart_toy", "[AI 분석] Trouble 조기경보 및 취약설비", "API 571 규칙 기반 판정 엔진 · eCMS 조치필요 추세", "bg-secondary-fixed text-on-secondary-fixed"]}[kind];
  $("catIcon").textContent = meta[0]; $("catTitle").textContent = meta[1]; $("catSub").textContent = meta[2]; $("catBadge").className = "px-2 py-0.5 rounded text-[11px] font-mono-tag font-bold " + meta[3]; $("catBadge").textContent = "…"; $("catBody").innerHTML = "불러오는 중…";
  const d = await api("/api/summary/" + kind);
  if(!d.available){ $("catBody").innerHTML = `<div class="text-on-surface-variant">자료 없음 ${esc(d.error || "")}</div>`; return; }
  const tileBox = (label, big, sub, cls = "") => `<div class="p-2.5 bg-surface-container-low rounded-lg border border-outline-variant/20"><div class="text-[11px] text-outline font-mono-tag">${label}</div><div class="text-[18px] font-bold font-mono-tag ${cls || "text-on-surface"} mt-0.5">${big}</div><div class="text-[10px] text-secondary font-medium">${sub}</div></div>`;
  const link = (tag, cls = "text-secondary") => `<a href="#" onclick="closeModal('catModal'); loadEquipment(${jsarg(tag)}); return false;" class="font-mono-tag font-bold ${cls}">${esc(tag)}</a>`;
  if(kind === "equipment"){
    $("catBadge").textContent = `TOTAL: ${fmt(d.total_machines)} UNITS`;
    const top4 = d.by_type.slice(0, 4), states = {}; d.recent_bad.forEach(r => states[r.state] = (states[r.state] || 0) + 1);
    const byPlant = plant ? d.by_plant.filter(p => p.k === plant) : d.by_plant.slice(0, 12);
    const total = d.by_plant.reduce((a, p) => a + p.n, 0);
    $("catBody").innerHTML = `<div class="grid grid-cols-2 md:grid-cols-4 gap-2">${top4.map(t => tileBox(esc(t.k), `${fmt(t.n)}기`, "eCMS 고정장치검사 대상")).join("")}</div>
      <div class="bg-surface-container-low/70 rounded-lg p-3 border border-outline-variant/20"><div class="flex items-center justify-between mb-2"><div class="text-body-sm font-bold text-on-surface flex items-center gap-1.5"><span class="material-symbols-outlined text-secondary text-[16px]">crisis_alert</span><span>공장(팀)별 점검 기록 분포 ${plant ? "— " + esc(plant) : ""}</span></div><span class="text-[11px] font-mono-tag text-outline">점검 ${fmt(d.total_rows)}건 · 캐시 ${esc(d.cache.date_max || "")}까지</span></div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-x-4 gap-y-1">${byPlant.map(p => `<div class="flex items-center gap-2 text-[11px] font-mono-tag"><span class="w-28 truncate">${esc(p.k)}</span><div class="flex-1 bg-surface-container-high h-2 rounded-full overflow-hidden"><div class="bg-secondary h-full" style="width:${Math.max(2, 100 * p.n / (byPlant[0]?.n || 1))}%"></div></div><span class="w-14 text-right">${fmt(p.n)}</span></div>`).join("")}</div>
        <div class="grid grid-cols-2 gap-3 mt-3"><div class="bg-surface-container-lowest p-2 rounded border border-outline-variant/20 flex flex-col gap-1"><div class="flex items-center justify-between text-[11px] font-mono-tag"><span class="text-error font-bold">RBI 등급 분포</span><span class="font-bold text-outline">미연동</span></div><div class="w-full bg-surface-container-high h-2 rounded-full overflow-hidden"></div><div class="text-[10px] text-on-surface-variant">API 581 평가 데이터가 없어 표시하지 않습니다</div></div><div class="bg-surface-container-lowest p-2 rounded border border-outline-variant/20 flex flex-col gap-1"><div class="flex items-center justify-between text-[11px] font-mono-tag"><span class="text-secondary font-bold">EDISON 도면 보유</span><span class="font-bold">${d.edison_files}개 파일</span></div><div class="w-full bg-surface-container-high h-2 rounded-full overflow-hidden flex"><div class="bg-secondary h-full" style="width:${Math.min(100, d.edison_files)}%"></div></div><div class="text-[10px] text-outline">Back_Data/EDISON 로컬 보유분 — DMS 직접 연동 아님</div></div></div></div>
      <div class="bg-surface-container-lowest rounded-lg border border-outline-variant/30 overflow-hidden"><div class="px-3 py-2 bg-surface-container-low font-bold text-[12px] text-on-surface flex items-center justify-between"><span>최근 조치필요 · 이상 설비 리스트</span><span class="font-mono-tag text-mono-tag bg-surface-container px-unit-xs py-unit-2xs rounded text-secondary font-semibold">eCMS</span></div>
        <table class="w-full text-left text-[12px]"><thead class="bg-surface-container text-on-surface-variant font-mono-tag text-[11px]"><tr class="border-b border-outline-variant/20"><th class="py-1.5 px-3">설비번호</th><th class="py-1.5 px-3">종류</th><th class="py-1.5 px-3">공장(팀)</th><th class="py-1.5 px-3">점검일</th><th class="py-1.5 px-3 text-right">판정</th></tr></thead><tbody class="divide-y divide-outline-variant/20 font-mono-tag">${d.recent_bad.map(r => `<tr class="${r.machine === TAG ? "bg-surface-container-high/40 font-semibold" : ""}"><td class="py-2 px-3">${link(r.machine)}</td><td class="py-2 px-3 text-on-surface font-sans">${esc(r.type)}</td><td class="py-2 px-3 text-outline">${esc(r.plant)}</td><td class="py-2 px-3 text-outline">${esc(r.date)}</td><td class="py-2 px-3 text-right"><span class="px-1.5 py-0.5 rounded bg-error-container/40 text-error text-[10px]">${esc(r.state)}</span></td></tr>`).join("")}</tbody></table></div>`;
    $("catFoot").textContent = `고정장치 ${fmt(d.total_machines)}종 · 점검기록 ${fmt(d.total_rows)}건 · 캐시 ${d.cache.date_max || ""}`;
  } else if(kind === "task"){
    $("catBadge").textContent = `NCR ${d.ncr.open}건 진행중`;
    $("catBody").innerHTML = `<div class="grid grid-cols-3 gap-2">${tileBox(`${d.plan.year} 검사계획 달성률`, d.plan.rate == null ? "—" : d.plan.rate + "%", `계획 ${d.plan.total}건 중 ${d.plan.done}건 실시 · 지연 ${d.plan.overdue}`, "text-secondary")}<div class="p-2.5 bg-surface-container-low rounded-lg border border-error/30"><div class="text-[11px] text-error font-mono-tag font-bold">NCR 진행 / 미결 현황</div><div class="text-[18px] font-bold font-mono-tag text-error mt-0.5">${d.ncr.open}건 진행 (총 ${d.ncr.total}건)</div><div class="text-[10px] text-error font-medium">긴급 ${d.ncr.urgent} · 기한경과 ${d.ncr.overdue} · 완료 ${d.ncr.closed}</div></div>${tileBox("대기 알람", `${d.alarms.length}${d.alarms.length >= 8 ? "+" : ""}`, "검사도래 · NCR발행필요 · 리마인드")}</div>
      <div class="bg-surface-container-low/70 rounded-lg p-3 border border-outline-variant/20"><div class="font-bold text-body-sm text-on-surface mb-2 flex items-center justify-between"><span>중점 미결 NCR 항목 브리핑</span><button type="button" onclick="closeModal('catModal'); openNcrModal();" class="px-2 py-0.5 bg-primary text-on-primary rounded text-[11px] font-mono-tag flex items-center gap-1"><span class="material-symbols-outlined text-[13px]">edit_note</span>신규 NCR 작성</button></div>
        <div class="space-y-1.5 text-[12px]">${d.ncr.list.map(n => `<div class="p-2 bg-surface-container-lowest rounded border-l-4 ${n.urgency === "긴급" ? "border-error" : "border-secondary"} flex items-center justify-between gap-2"><div class="flex items-center gap-2 min-w-0"><span class="font-mono-tag font-bold ${n.urgency === "긴급" ? "text-error" : "text-secondary"}">${esc(n.ncr_no)}</span>${link(n.eq_id, "text-on-surface")}<span class="font-semibold truncate">${esc(n.title)}</span></div><span class="text-[11px] font-mono-tag ${n.status === "발행" ? "bg-error-container/40 text-error" : "bg-surface-container text-secondary"} px-2 py-0.5 rounded whitespace-nowrap">${esc(n.status)}${n.due ? " · " + esc(n.due) : ""}</span></div>`).join("") || "—"}</div></div>
      <div class="bg-surface-container-low/70 rounded-lg p-3 border border-outline-variant/20"><div class="font-bold text-body-sm text-on-surface mb-2">대기 알람</div><div class="space-y-1 text-[12px]">${d.alarms.map(a => `<div class="p-1.5 bg-surface-container-lowest rounded flex items-center gap-2"><span class="px-1.5 py-0.5 rounded bg-tertiary-fixed/70 text-on-tertiary-fixed-variant text-[10px] font-mono-tag font-bold">${esc(a.kind)}</span>${link(a.eq_id)}<span class="text-[11px] text-on-surface-variant truncate">${esc(a.message)}</span><span class="ml-auto text-[10px] text-outline font-mono-tag">${esc(a.due || "")}</span></div>`).join("") || "—"}</div><div class="text-[11px] text-outline mt-2">자세한 처리는 기존 시스템 <a class="underline" href="http://localhost:5000/workboard" target="_blank">업무 현황판</a> · <a class="underline" href="http://localhost:5000/ncrboard" target="_blank">NCR 추적</a></div></div>`;
    $("catFoot").textContent = `업무흐름 DB · 오늘 ${d.today} · eCMS 오늘 등록 ${d.ecms_today}건`;
  } else {
    const t = d.trouble || {top: []};
    $("catBadge").textContent = "ENGINE ACTIVE";
    $("catBody").innerHTML = `<div class="p-3 bg-surface-container-low rounded-lg border border-secondary/30 flex items-start gap-3"><div class="w-9 h-9 rounded-lg bg-secondary text-on-secondary flex items-center justify-center shrink-0"><span class="material-symbols-outlined text-[20px]">psychology</span></div><div><div class="text-body-sm font-bold text-on-surface flex items-center gap-2">API 571 손상기구 판정 엔진<span class="px-1.5 py-0.2 rounded bg-secondary/20 text-secondary text-[10px] font-mono-tag font-bold">KB ${d.engine.kb}종</span></div><p class="text-[12px] text-on-surface-variant mt-0.5">${esc(d.engine.note)}</p></div></div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5">
        <div class="p-3 bg-surface-container-lowest rounded-lg border border-outline-variant/30"><div class="text-label-sm font-bold text-error flex items-center gap-1 mb-1"><span class="material-symbols-outlined text-[15px]">warning</span><span>Trouble 이상징후 — 최근 30일 조치필요·이상 ${fmt(t.n)}건 / ${fmt(t.machines)}설비</span></div>${t.top.map(x => `<div class="flex items-center gap-2 py-0.5 border-b border-dashed border-outline-variant/30 text-[12px]">${link(x.machine)}<span class="text-[11px] text-outline">${esc(x.plant)} · ${esc(x.type)}</span><span class="ml-auto font-mono-tag text-error font-bold">${x.n}건</span></div>`).join("")}</div>
        <div class="p-3 bg-surface-container-lowest rounded-lg border border-outline-variant/30"><div class="text-label-sm font-bold text-secondary flex items-center gap-1 mb-1"><span class="material-symbols-outlined text-[15px]">query_stats</span><span>만성 취약 설비 사전 경고 (업무흐름 분석)</span></div>${(d.weak || []).map(w => `<div class="py-0.5 border-b border-dashed border-outline-variant/30 text-[12px]">${link(w.eq_id || "")} <span class="px-1.5 py-0.5 rounded bg-tertiary-fixed/70 text-on-tertiary-fixed-variant text-[10px] font-mono-tag">${esc(String(w.flags || w.reasons || w.kind || "취약"))}</span><div class="text-[11px] text-on-surface-variant">${esc(w.opinion || "")}</div></div>`).join("") || "<span class='text-outline'>—</span>"}</div></div>
      <div class="p-3 bg-surface-container-lowest rounded-lg border border-outline-variant/30"><div class="text-label-sm font-bold text-on-surface flex items-center gap-1 mb-1"><span class="material-symbols-outlined text-[15px] text-secondary">biotech</span>Damage Mechanism — NCR 연결 설비 수 (확정 / 추정 사건)</div>${(d.mechanisms || []).map(m => `<div class="flex items-center gap-2 py-0.5 border-b border-dashed border-outline-variant/30 text-[12px]"><span class="truncate">${esc(m.title)}</span><span class="ml-auto font-mono-tag">${m.n_equip}대</span>${srcTag("확정")} ${m.confirmed} ${srcTag("추정")} ${m.estimated}</div>`).join("")}<div class="text-[11px] text-outline mt-1">기구별 설비 목록 · 상태: 기존 시스템 <a class="underline" href="http://localhost:5000/ecms?mode=dm" target="_blank">/ecms 손상기구별</a></div></div>`;
    $("catFoot").textContent = `판정 엔진 KB ${d.engine.kb}종 · 검사원 판단 대조 1순위 63.6%`;
  }
}

/* ───── NCR 초안 모달 (디자인 2-STEP) ───── */
let S1 = {ecms: [], maps: [], ncr: []}, S1TAB = "ecms", DRAFT = null;
async function openNcrModal(){
  if(!EQ){ toast("설비를 먼저 선택하세요"); return; }
  openModalEl("ncrModal"); ncrGoStep1(); DRAFT = null; $("n2codes").classList.add("hidden");
  $("ncrModalSub").textContent = `${EQ.tag} (${EQ.name || EQ.type}) · TAG: ${EQ.key} · ${EQ.plant}`;
  $("n2writer").value = `${DEPT.split(" ")[0]} ${USER}`; $("n2date").value = today();
  $("s1Body").innerHTML = `<div class="text-outline p-2">이력 불러오는 중…</div>`;
  const [e, m, n] = await Promise.all([api(`/api/equipment/${encodeURIComponent(TAG)}/ecms`), api(`/api/equipment/${encodeURIComponent(TAG)}/maps`), api(`/api/equipment/${encodeURIComponent(TAG)}/ncr`)]);
  S1.ecms = (e.rows || []).slice(0, 40).map((r, i) => ({v: `${r.date} | ${r.item} ${r.state}${r.text ? " — " + r.text.slice(0, 50) : ""}`, date: r.date, tag: isBad(r.state) ? (i === 0 || i < 2 ? "최근 이상점" : r.state) : r.plan || r.check_type || "정기점검", tagBad: isBad(r.state), title: `${r.item}${r.check_type ? " (" + r.check_type + ")" : ""}`, right: `검사원: ${r.checker || "—"}`, desc: r.text || r.position || "성적서 소견 본문 미추출", bad: isBad(r.state), text: r.text}));
  S1.maps = (m.rows || []).map(r => ({v: `${fdate(r.date)} | MAPS ${r.title}`, date: `${fdate(r.date)}`, tag: r.insnr, tagBad: false, title: r.title, right: r.status || "", desc: [r.group, r.item, r.period].filter(Boolean).join(" · "), bad: false}));
  S1.ncr = [...n.live.map(x => ({v: `${x.ncr_no} | ${x.title}`, date: x.ncr_no, tag: x.status, tagBad: x.status !== "조치완료", title: x.title, right: `${x.issue_date || ""}${x.status === "조치완료" && x.closed_date ? " 종결" : ""}`, desc: (x.sections || {})["문제점"] || "", bad: x.status !== "조치완료"})), ...n.archive.map(x => ({v: `${x.date} | ${x.title}`, date: x.ncr_no || x.date, tag: vko(x.verdict) || (/조치완료/.test(x.title) ? "조치완료" : "발행"), tagBad: /open|recur|repeat/.test(x.verdict), title: x.title, right: `${x.last_date || x.date}`, desc: [x.issue, (x.mechanisms || []).map(z => z.title).join(", ")].filter(Boolean).join(" · "), bad: /open|recur|repeat/.test(x.verdict)}))];
  $("s1nEcms").textContent = S1.ecms.length + "건"; $("s1nMaps").textContent = S1.maps.length + "건"; $("s1nNcr").textContent = S1.ncr.length + "건";
  document.querySelectorAll(".s1tab").forEach(b => b.onclick = () => { S1TAB = b.dataset.s1; renderS1(); });
  S1TAB = "ecms"; renderS1();
}
function renderS1(){
  document.querySelectorAll(".s1tab").forEach(b => b.className = "s1tab flex items-center gap-1.5 px-3 py-1.5 rounded-t-md font-label-md text-[13px] " + (b.dataset.s1 === S1TAB ? "font-bold border-b-2 border-primary text-on-surface bg-surface-container-low" : "font-medium text-on-surface-variant hover:text-on-surface transition-colors"));
  const list = S1[S1TAB];
  $("s1Body").innerHTML = list.length ? list.map((x, i) => `<label class="p-3 bg-surface-container-lowest hover:bg-surface-container-low/80 rounded-lg border border-outline-variant/30 cursor-pointer flex items-start gap-3 transition-colors shadow-sm"><input type="checkbox" class="hist mt-1 w-4 h-4 rounded" data-k="${S1TAB}" data-i="${i}" ${x.bad && i < 3 ? "checked" : ""} onchange="updSel()"><div class="flex-1 min-w-0"><div class="flex items-center justify-between gap-2 flex-wrap"><div class="flex items-center gap-2 flex-wrap"><span class="font-mono-tag text-[12px] font-bold ${S1TAB === "ncr" ? "text-error" : S1TAB === "maps" ? "text-secondary" : "text-on-surface"}">${esc(x.date)}</span><span class="px-1.5 py-0.5 rounded text-[10px] font-mono-tag font-bold ${x.tagBad ? "bg-error-container text-on-error-container" : "bg-surface-container text-on-surface-variant"}">${esc(x.tag)}</span><span class="text-body-sm font-semibold text-on-surface">${esc(x.title)}</span></div><span class="text-[11px] font-mono-tag text-outline">${esc(x.right)}</span></div><p class="text-[12px] text-on-surface-variant mt-1 clamp2">${esc(x.desc)}</p></div></label>`).join("") : `<div class="text-outline p-2">이력 없음</div>`;
  updSel();
}
function selected(){ return [...document.querySelectorAll(".hist:checked")].map(c => S1[c.dataset.k][+c.dataset.i]); }
function updSel(){ $("selCount").textContent = `선택된 이력: ${selected().length}건`; }
function setStep(n){ const on = "px-1.5 py-0.5 rounded bg-primary text-on-primary font-bold", off = "px-1.5 py-0.5 rounded bg-surface-container-high text-on-surface-variant font-medium"; $("stepB1").className = n === 1 ? on : off; $("stepB2").className = n === 2 ? on : off; $("stepT1").className = n === 1 ? "font-semibold text-on-surface" : "text-on-surface-variant font-medium"; $("stepT2").className = n === 2 ? "font-semibold text-on-surface" : "text-on-surface-variant font-medium"; }
function ncrGoStep1(){ $("ncrStep1").classList.remove("hidden"); $("ncrStep2").classList.add("hidden"); setStep(1); }
async function ncrGoStep2(){
  const sel = selected();
  $("ncrStep1").classList.add("hidden"); $("ncrStep2").classList.remove("hidden"); setStep(2);
  $("n2hist").value = sel.map(s => s.v).join(" / ") || "선택된 연동 이력 없음 (직접 입력 가능)";
  const withText = sel.find(s => s.text) || S1.ecms.find(s => s.bad && s.text);
  if(!$("n2finding").value.trim()) $("n2finding").value = withText ? withText.text : "";
  const d = await api(`/api/equipment/${encodeURIComponent(TAG)}/damage`);
  const c = d.live && d.live.candidates && d.live.candidates[0], linked = d.linked[0];
  $("n2head").innerHTML = `<div class="flex flex-col"><span class="text-[11px] text-outline font-mono-tag">설비 등급 / 위험도</span><div class="font-mono-tag text-[13px] font-bold text-outline flex items-center gap-1 mt-0.5"><span class="w-2 h-2 rounded-full bg-outline-variant"></span>RBI 미연동</div><span class="text-[10px] text-on-surface-variant">${EQ.type} · ${esc(EQ.plant)}</span></div>
    <div class="flex flex-col border-t md:border-t-0 md:border-l border-outline-variant/20 pt-1 md:pt-0 md:pl-2.5"><span class="text-[11px] text-outline font-mono-tag">점검 부위 및 재질 (MOC)</span><div class="font-mono-tag text-[13px] font-bold text-on-surface mt-0.5 truncate">${esc(EQ.tag)} · ${esc(EQ.material) || "재질 미상"}</div><span class="text-[10px] text-secondary font-medium">운전조건: ${esc(EQ.op_temp) || "—"} · ${esc(EQ.op_press) || "—"} · ${esc(EQ.fluid) || "유체 미상"}</span></div>
    <div class="flex flex-col border-t md:border-t-0 md:border-l border-outline-variant/20 pt-1 md:pt-0 md:pl-2.5"><span class="text-[11px] text-outline font-mono-tag">추정 손상기구 (API 571)</span><div class="font-mono-tag text-[13px] font-bold text-secondary mt-0.5 truncate">${c ? esc(c.title) + " (§" + esc(c.id) + ")" : linked ? esc(linked.title) + " (§" + esc(linked.id) + ")" : "판정 입력 없음"}</div><span class="text-[10px] text-on-surface-variant">${c ? "엔진 신뢰도 " + esc(c.confidence) : ""}${linked ? (c ? " · " : "") + "NCR 이력 확정 " + linked.n_confirmed + " / 추정 " + linked.n_estimated : ""}</span></div>`;
  $("n2head").dataset.dm = c ? JSON.stringify({id: c.id, name: c.title}) : linked ? JSON.stringify({id: linked.id, name: linked.title}) : "";
  if(!$("n2cause").value.trim() && (c || linked)) $("n2cause").value = c ? `${c.title} (API 571 §${c.id}) — 엔진 신뢰도 ${c.confidence}. ${c.summary || ""}` : `${linked.title} (API 571 §${linked.id}) — 이 설비 NCR 이력 확정 ${linked.n_confirmed}건`;
}
async function ncrMakeDraft(){
  const finding = $("n2finding").value.trim(); if(!finding){ toast("문제점(검사 소견)을 입력하세요"); return; }
  const r = await fetch("/api/ncr/draft", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({tag: EQ.tag, equipment: EQ.name || EQ.type, material: EQ.material, temperature: EQ.op_temp, pressure: EQ.op_press, service: EQ.fluid, finding, location: "", nde: "", remark: $("n2hist").value, inspector: $("n2writer").value})});
  const j = await r.json(); if(j.error){ toast(j.error); return; }
  DRAFT = j; const sec = j.sections || {};
  const txt = v => Array.isArray(v) ? v.join("\n") : (v || "");
  if(txt(sec["원인"])) $("n2cause").value = txt(sec["원인"]);
  if(txt(sec["대책"])) $("n2plan").value = txt(sec["대책"]) + (txt(sec["조치결과"]) ? "\n\n[조치결과 확인 항목]\n" + txt(sec["조치결과"]) : "");
  if(j.codes && j.codes.length){ $("n2codes").classList.remove("hidden"); $("n2codes").innerHTML = `<b>인용 코드</b> ${j.codes.map(c => typeof c === "string" ? esc(c) : esc((c.id || "") + " " + (c.name_ko || c.clause || ""))).join(" · ")}`; }
  showNcrToast("초안을 생성했습니다 — 원인·대책란을 검토하고 발행하세요");
}
function showNcrToast(msg){ const t = $("ncrToast"); $("ncrToastText").textContent = msg; t.classList.remove("hidden"); setTimeout(() => t.classList.add("hidden"), 2600); }
async function ncrIssue(){
  const finding = $("n2finding").value.trim(); if(!finding){ toast("문제점(검사 소견)을 입력하세요"); return; }
  if(!confirm(`${EQ.tag} 에 NCR 을 발행(업무흐름 등록)합니다. 계속할까요?`)) return;
  const dm = $("n2head").dataset.dm ? JSON.parse($("n2head").dataset.dm) : {};
  const body = {eq_id: EQ.tag, eq_name: EQ.name || EQ.type, plant: EQ.plant, title: finding.split(/[.\n]/)[0].slice(0, 60), urgency: $("n2urg").value, dm_id: dm.id, dm_name: dm.name, owner: $("n2writer").value, issue_date: $("n2date").value || today(),
    codes: ((DRAFT && DRAFT.codes) || []).map(c => typeof c === "string" ? c : c.id).join(","),
    sections: {"문제점": finding, "원인": $("n2cause").value, "대책": $("n2plan").value, "조치결과": "", "검사구분": $("n2kind").value, "유관부서": $("n2dept").value, "조치희망일": $("n2due").value, "이력": $("n2hist").value}};
  const btn = $("btnIssue"); btn.disabled = true;
  const r = await fetch("/api/ncr/issue", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); const j = await r.json(); btn.disabled = false;
  if(j.error){ toast(j.error); return; }
  showNcrToast(`NCR 발행 완료 — 업무흐름 #${j.id} (NCR 추적 화면에 올라갑니다)`); setTimeout(() => { closeModal("ncrModal"); CACHE = {}; loadEquipment(TAG); }, 1800);
}

/* ───── ECMS 점검일지 모달 (디자인 6절) ───── */
async function openEcmsModal(){
  if(!EQ){ toast("설비를 먼저 선택하세요"); return; }
  openModalEl("ecmsModal"); $("e1sub").textContent = `고정장치 360 검사이력 연동 시스템 · ${EQ.tag}`; $("e1tag").value = EQ.tag; $("e1type").textContent = EQ.type || ""; $("e1name").textContent = EQ.name || EQ.type; $("e1plant").textContent = [EQ.plant, EQ.unit].filter(Boolean).join(" · "); $("e1date").value = today(); $("e1writer").value = USER;
  const ed = await api(`/api/equipment/${encodeURIComponent(TAG)}/edison`);
  $("e1src").textContent = `출처: ${ed.source || "—"}`;
  const box = (l, v, s, c = "text-on-surface") => `<div class="p-2.5 bg-surface-container-lowest rounded-lg border border-outline-variant/25 flex flex-col gap-0.5"><span class="text-[10px] text-outline block font-sans font-medium">${l}</span><div class="font-bold ${c} text-[13px] truncate" title="${esc(v)}">${esc(v) || "—"}</div><span class="text-[10px] text-outline truncate">${esc(s)}</span></div>`;
  $("e1info").innerHTML = box("설계조건 (Design Cond.)", [ed.design.pressure, ed.design.temp].filter(Boolean).join(" / "), `두께 ${ed.design.thickness || "—"}`, "text-secondary") + box("운전조건 (Operating Cond.)", [ed.operating.pressure, ed.operating.temp].filter(Boolean).join(" / "), `Fluid: ${ed.operating.fluid || "—"}`) + box("재질 (MOC)", ed.material, "") + box("기기 규격 (Dimension)", EQ.size, `부식여유 ${ed.design.corr_allow || "—"}`) + box("설비 종류", EQ.type + (EQ.type_detail ? " · " + EQ.type_detail : ""), EQ.plant_raw ? "eCMS " + EQ.plant_raw : "") + box("취급 유체 (Fluid)", ed.operating.fluid || EQ.fluid, "");
  document.querySelectorAll("#e1methods label").forEach(l => { const cb = l.querySelector("input"); l.classList.toggle("on", cb.checked); l.onclick = e => { e.preventDefault(); cb.checked = !cb.checked; l.classList.toggle("on", cb.checked); }; });
}
async function submitEcmsLog(){
  if(!$("e1finding").value.trim()){ toast("검사내용을 입력하세요"); return; }
  const methods = [...document.querySelectorAll("#e1methods input:checked")].map(c => c.value);
  const body = {eq_id: EQ.tag, eq_name: EQ.name || EQ.type, plant: EQ.plant, insp_date: $("e1date").value, methods, part: $("e1part").value, judgement: $("e1judge").value, finding: $("e1finding").value, inspector: $("e1writer").value, t_now: $("e1tnow").value, t_min: $("e1tmin").value};
  const btn = $("btnEcmsLog"); btn.disabled = true;
  const r = await fetch("/api/ecms/log", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); const j = await r.json(); btn.disabled = false;
  if(j.error){ toast(j.error); return; }
  toast(`점검일지 등록 — 검사결과 #${j.result_id}${j.alarm ? " · NCR 발행 알람 생성" : ""}`); closeModal("ecmsModal"); $("e1finding").value = ""; CACHE = {};
}

/* ───── MAPS 보고서 모달 (디자인 6절) ───── */
const MAPS_KINDS = [["T/A 전수 개방검사", "정기보수 종합검사"], ["OSI 온스트림", "운전 중 두께/열화상"], ["비계획 S/D 긴급", "임시 정지 점검"], ["정밀 법정검사", "KOSHA / KGS 인허가"]];
async function openMapsModal(){
  if(!EQ){ toast("설비를 먼저 선택하세요"); return; }
  openModalEl("mapsModal"); $("m1tag").textContent = `TAG: ${EQ.key}`; $("m1date").value = today(); $("m1writer").value = USER;
  const cell = (l, v, c = "text-on-surface") => `<div class="p-2 bg-surface-container-lowest rounded border border-outline-variant/20"><span class="text-[10px] text-outline block">${l}</span><span class="font-bold ${c} truncate block" title="${esc(v)}">${esc(v) || "—"}</span></div>`;
  $("m1info").innerHTML = cell("설비명", `${EQ.tag} (${EQ.name || EQ.type})`) + cell("소속 공정", [EQ.plant, EQ.unit].filter(Boolean).join(" · "), "text-secondary") + cell("재질 사양", EQ.material) + cell("위험도 등급", "RBI 미연동", "text-outline");
  $("m1kinds").innerHTML = MAPS_KINDS.map(([k, s], i) => `<label class="mk p-2.5 ${i === 0 ? "bg-primary text-on-primary border-primary" : "bg-surface-container-low hover:bg-surface-container text-on-surface border-outline-variant/30"} rounded-lg border flex flex-col gap-0.5 cursor-pointer transition-colors"><div class="flex items-center justify-between"><span class="font-bold">${k}</span><input type="radio" name="mkind" value="${k}" ${i === 0 ? "checked" : ""} class="accent-secondary"></div><span class="text-[11px] ${i === 0 ? "opacity-85" : "text-outline"} font-mono-tag">${s}</span></label>`).join("");
  document.querySelectorAll(".mk input").forEach(r => r.onchange = () => document.querySelectorAll(".mk").forEach(l => { const on = l.querySelector("input").checked; l.className = `mk p-2.5 ${on ? "bg-primary text-on-primary border-primary" : "bg-surface-container-low hover:bg-surface-container text-on-surface border-outline-variant/30"} rounded-lg border flex flex-col gap-0.5 cursor-pointer transition-colors`; }));
  const [ed, e, n, d] = await Promise.all([api(`/api/equipment/${encodeURIComponent(TAG)}/edison`), api(`/api/equipment/${encodeURIComponent(TAG)}/ecms`), api(`/api/equipment/${encodeURIComponent(TAG)}/ncr`), api(`/api/equipment/${encodeURIComponent(TAG)}/damage`)]);
  $("m1drawings").innerHTML = ed.drawings.length ? ed.drawings.slice(0, 6).map(f => `<label class="p-2 bg-surface-container-lowest rounded border border-outline-variant/30 flex items-center gap-2 cursor-pointer hover:bg-surface-container-low/70"><input type="checkbox" checked class="msel accent-secondary" value="도면 ${esc(f.filename)}"><div class="min-w-0 flex-1"><div class="text-[12px] font-bold font-mono-tag text-on-surface truncate">${esc(f.filename.replace(/\.[^.]+$/, ""))}</div><div class="text-[10px] text-outline truncate">${f.kind} · ${f.size_kb} KB</div></div></label>`).join("") : `<div class="text-[11px] text-outline">이 설비의 도면 파일이 없습니다</div>`;
  const rows = (e.rows || []).slice(0, 6);
  $("m1ecms").innerHTML = rows.length ? rows.map(r => `<label class="p-2 bg-surface-container-lowest rounded border border-outline-variant/30 flex items-start gap-2 cursor-pointer"><input type="checkbox" ${isBad(r.state) ? "checked" : ""} class="msel accent-secondary mt-0.5" value="${esc(r.date)} ${esc(r.item)} ${esc(r.state)}${r.text ? " — " + esc(r.text.slice(0, 80)) : ""}"><div class="min-w-0"><span class="font-bold text-on-surface">${esc(r.date)} · ${esc(r.item)}</span><div class="text-[11px] ${isBad(r.state) ? "text-error" : "text-outline"} font-mono-tag mt-0.5 truncate">${esc(r.state)} · ${esc(r.text ? r.text.slice(0, 70) : r.position || "소견 본문 없음")}</div></div></label>`).join("") : `<div class="text-[11px] text-outline">eCMS 점검 기록 없음</div>`;
  const openLive = n.live.filter(x => x.status !== "조치완료"), openArch = n.archive.filter(x => /open|recur|repeat/.test(x.verdict));
  let ncrItems = [...openLive.map(x => `<label class="p-2 bg-surface-container-lowest rounded border border-outline-variant/30 flex items-center justify-between cursor-pointer"><div class="flex items-center gap-2 min-w-0"><input type="checkbox" checked class="msel accent-secondary" value="NCR ${esc(x.ncr_no)} ${esc(x.title)}"><span class="font-mono-tag font-bold text-error">${esc(x.ncr_no)}</span><span class="text-on-surface font-semibold truncate">${esc(x.title)}</span></div><span class="text-[10px] font-mono-tag bg-error-container/40 text-error px-1.5 py-0.5 rounded font-bold whitespace-nowrap">${esc(x.status)}</span></label>`), ...openArch.slice(0, 4).map(x => `<label class="p-2 bg-surface-container-lowest rounded border border-outline-variant/30 flex items-center justify-between cursor-pointer"><div class="flex items-center gap-2 min-w-0"><input type="checkbox" checked class="msel accent-secondary" value="NCR ${esc(x.title)}"><span class="font-mono-tag font-bold text-error">${esc(x.ncr_no || x.date)}</span><span class="text-on-surface font-semibold truncate">${esc(x.title)}</span></div><span class="text-[10px] font-mono-tag bg-error-container/40 text-error px-1.5 py-0.5 rounded font-bold whitespace-nowrap">${esc(vko(x.verdict))}</span></label>`)];
  if(d.linked.length) ncrItems.push(`<label class="p-2 bg-surface-container-lowest rounded border border-outline-variant/30 flex items-center justify-between cursor-pointer"><div class="flex items-center gap-2 min-w-0"><input type="checkbox" checked class="msel accent-secondary" value="API 571 손상기구 ${d.linked.slice(0, 3).map(m => m.title).join(", ")}"><span class="font-mono-tag font-bold text-secondary">API 571 손상기구</span><span class="text-on-surface truncate">${d.linked.slice(0, 3).map(m => esc(m.title)).join(", ")}</span></div><span class="text-[10px] font-mono-tag bg-surface-container text-secondary px-1.5 py-0.5 rounded font-bold whitespace-nowrap">확정 ${d.linked.reduce((a, m) => a + m.n_confirmed, 0)} · 추정 ${d.linked.reduce((a, m) => a + m.n_estimated, 0)}</span></label>`);
  $("m1ncr").innerHTML = ncrItems.join("") || `<div class="text-[11px] text-outline">미결 NCR·손상기구 기록 없음</div>`;
  document.querySelectorAll("#m1verdicts .mv").forEach(b => b.onclick = () => { document.querySelectorAll("#m1verdicts .mv").forEach(x => x.className = "mv px-2.5 py-0.5 rounded text-[11px] font-medium bg-surface-container text-on-surface hover:bg-surface-container-high"); b.className = "mv px-2.5 py-0.5 rounded text-[11px] font-bold bg-secondary text-on-secondary shadow-sm"; });
  if(!$("m1summary").value.trim()) $("m1summary").value = `${EQ.tag} (${EQ.name || EQ.type}) 검사 결과 — 선택 항목: ` + [...document.querySelectorAll(".msel:checked")].slice(0, 4).map(c => c.value).join(" / ");
}
async function submitMapsReport(){
  if(!$("m1summary").value.trim()){ toast("검사결과 요약을 입력하세요"); return; }
  const vb = document.querySelector("#m1verdicts .mv.bg-secondary") || document.querySelector("#m1verdicts .mv");
  const kind = (document.querySelector(".mk input:checked") || {}).value || "";
  const sel = [...document.querySelectorAll(".msel:checked")].map(c => c.value);
  const body = {eq_id: EQ.tag, eq_name: EQ.name || EQ.type, plant: EQ.plant, insp_date: $("m1date").value, kind, summary: $("m1summary").value + (sel.length ? "\n\n[취합 항목]\n" + sel.join("\n") : "") + `\n[판정] ${vb ? vb.dataset.v : ""}`, verdict: vb ? vb.dataset.j : "", inspector: $("m1writer").value};
  const btn = $("btnMaps"); btn.disabled = true;
  const r = await fetch("/api/maps/report", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); const j = await r.json(); btn.disabled = false;
  if(j.error){ toast(j.error); return; }
  toast(`검사보고서 기록 등록 — 검사결과 #${j.result_id}`); closeModal("mapsModal"); $("m1summary").value = ""; CACHE = {};
}

/* ───── 시작 ───── */
(function init(){
  const b = document.body; let tag = b.dataset.tag || "";
  if(!tag){ try { tag = localStorage.getItem("fms.lastTag") || ""; } catch(e) {} }
  if(!tag) tag = b.dataset.defaultTag || "";
  if(tag) loadEquipment(tag); else { $("empty").classList.remove("hidden"); $("eqWrap").style.display = "none"; }
})();

/* ───── Q&A — 헤더 우측 상단. 질문·불만사항·개선요청을 누구나 쓰고 답글을 단다. 앱 전용 DB(로컬: FMS/data/fms_qna.sqlite) ───── */
let QNA = [], QNA_F = "";
const QNA_CAT_CLS = {"불만사항": "bg-error-container/40 text-error", "오류 신고": "bg-error text-on-error", "개선 요청": "bg-tertiary-fixed/70 text-on-tertiary-fixed-variant", "질문": "bg-surface-container-high text-secondary", "기타": "bg-surface-container text-on-surface-variant"};
const QNA_ST_CLS = {"접수": "bg-error-container/40 text-error", "답변완료": "bg-tertiary-fixed/70 text-on-tertiary-fixed-variant", "처리완료": "bg-surface-container-high text-secondary"};
const qnaUrl = p => (window.APP_ROOT || "") + p;
async function qnaBadge(){ const b = $("qnaBadge"); if(!b) return; try { const j = await (await fetch(qnaUrl("/api/qna/counts"))).json(); b.textContent = j.open || ""; b.classList.toggle("hidden", !j.open); } catch(e) {} }
async function openQna(){ openModalEl("qnaModal"); if(!$("q1writer").value) $("q1writer").value = USER.trim(); if(EQ && !$("q1eq").value) $("q1eq").value = EQ.tag; await loadQna(); }
async function loadQna(){ try { const j = await (await fetch(qnaUrl("/api/qna"))).json(); QNA = j.items || []; if(j.error) toast(j.error, 4000); } catch(e) { QNA = []; } renderQna(); }
function renderQna(){
  const cnt = {"": QNA.length}; QNA.forEach(x => { cnt[x.status] = (cnt[x.status] || 0) + 1; });
  $("qnaFilters").innerHTML = [["", "전체"], ["접수", "접수"], ["답변완료", "답변완료"], ["처리완료", "처리완료"]].map(([k, l]) => `<button type="button" data-f="${k}" class="px-2 py-0.5 rounded text-[11px] font-medium ${k === QNA_F ? "bg-secondary text-on-secondary font-bold" : "bg-surface-container text-on-surface-variant hover:bg-surface-container-high"}">${l} <span class="font-mono-tag">${cnt[k] || 0}</span></button>`).join("");
  $("qnaFilters").querySelectorAll("button").forEach(b => { b.onclick = () => { QNA_F = b.dataset.f; renderQna(); }; });
  const rows = QNA.filter(x => !QNA_F || x.status === QNA_F);
  $("qnaList").innerHTML = rows.length ? rows.map(x => `<div class="p-3 bg-surface-container-low rounded-lg border border-outline-variant/30">
    <div class="flex items-center gap-2 flex-wrap">${pill(x.category, QNA_CAT_CLS[x.category])}<b class="text-[13px] text-on-surface">${esc(x.title)}</b>${x.eq_id ? `<a href="?tag=${encodeURIComponent(x.eq_id)}" class="font-mono-tag text-[11px] text-secondary hover:underline">${esc(x.eq_id)}</a>` : ""}<span class="ml-auto">${pill(x.status, QNA_ST_CLS[x.status])}</span></div>
    <div class="mt-1.5 whitespace-pre-wrap text-on-surface leading-relaxed">${esc(x.body)}</div>
    <div class="mt-1 text-[10px] text-outline font-mono-tag">${esc(x.author)}${x.dept ? " · " + esc(x.dept) : ""} · ${esc(x.created_at)} · #${x.id}</div>
    ${(x.replies || []).map(r => `<div class="mt-1.5 ml-3 pl-2 border-l-2 border-secondary/40"><div class="whitespace-pre-wrap text-on-surface">${esc(r.body)}</div><div class="text-[10px] text-outline font-mono-tag">↳ ${esc(r.author)} · ${esc(r.created_at)}</div></div>`).join("")}
    <div class="mt-2 flex items-center gap-1.5"><input id="qr${x.id}" class="fld py-1" placeholder="답글 · 처리 상황을 남기세요 (Enter)" onkeydown="if(event.key === 'Enter') replyQna(${x.id})"><button type="button" onclick="replyQna(${x.id})" class="px-2.5 py-1 rounded-lg bg-secondary text-on-secondary text-[11px] font-bold whitespace-nowrap">답글</button>${x.status !== "처리완료" ? `<button type="button" onclick="qnaStatus(${x.id}, '처리완료')" class="px-2.5 py-1 rounded-lg border border-outline-variant/40 text-[11px] text-on-surface whitespace-nowrap" title="담당자가 조치를 마쳤을 때 누릅니다">처리완료</button>` : `<button type="button" onclick="qnaStatus(${x.id}, '접수')" class="px-2.5 py-1 rounded-lg border border-outline-variant/40 text-[11px] text-on-surface-variant whitespace-nowrap">다시 열기</button>`}</div>
  </div>`).join("") : `<div class="text-outline py-6 text-center">아직 글이 없습니다. 첫 의견을 남겨 주세요.</div>`;
}
async function qnaPost(path, body){ const r = await fetch(qnaUrl(path), {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); const j = await r.json(); if(j.error){ toast(j.error, 3500); return null; } return j; }
async function submitQna(btn){
  const title = $("q1title").value.trim(), body = $("q1body").value.trim(), author = $("q1writer").value.trim();
  if(!title){ toast("제목을 입력하세요"); return; } if(!body){ toast("내용을 입력하세요"); return; } if(!author){ toast("작성자를 입력하세요"); return; }
  btn.disabled = true; const j = await qnaPost("/api/qna", {category: $("q1cat").value, title, body, eq_id: $("q1eq").value.trim(), author, dept: DEPT}); btn.disabled = false;
  if(!j) return; toast(`등록했습니다 (#${j.id}) — 답글이 달리면 이 창에서 보입니다`); $("q1title").value = ""; $("q1body").value = ""; QNA_F = ""; await loadQna(); qnaBadge(); }
async function replyQna(id){ const el = $("qr" + id), body = el.value.trim(); if(!body){ toast("답글 내용을 입력하세요"); return; } const author = $("q1writer").value.trim() || USER.trim();
  const j = await qnaPost(`/api/qna/${id}/reply`, {body, author}); if(!j) return; toast("답글을 남겼습니다"); await loadQna(); qnaBadge(); }
async function qnaStatus(id, status){ const j = await qnaPost(`/api/qna/${id}/status`, {status}); if(!j) return; toast(`#${id} → ${status}`); await loadQna(); qnaBadge(); }
qnaBadge();
