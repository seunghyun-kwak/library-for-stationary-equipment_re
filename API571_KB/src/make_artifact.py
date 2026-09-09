# -*- coding: utf-8 -*-
"""지식베이스 -> 단일 HTML 참조 페이지 생성.

설비검사팀이 현장·회의에서 바로 열어 쓰는 브라우저 참조판.
설비 / 재질 / 유체 / 증상 4개 축으로 66개 손상기구를 걸러 볼 수 있다.

실행: python src/make_artifact.py [출력경로]
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from taxonomy import CATEGORY, EQUIPMENT, FLUID, MATERIAL, MORPHOLOGY, NDE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_PATH = os.path.join(ROOT, "data", "api571_kb.json")
DEFAULT_OUT = os.path.join(ROOT, "docs", "api571_reference.html")

CAT_ORDER = ["MECH", "THIN", "HTC", "EAC", "REF_THIN", "REF_EAC", "REF_ETC"]
CAT_SHORT = {
    "MECH": "기계·야금", "THIN": "감육", "HTC": "고온부식", "EAC": "환경균열",
    "REF_THIN": "공정감육", "REF_EAC": "공정균열", "REF_ETC": "공정기타",
}

CSS = """
:root {
  --bg:#EDF1F0; --surface:#FFFFFF; --surface-2:#F6F8F7; --surface-3:#E7EDEB;
  --ink:#131C1A; --ink-2:#4A5956; --ink-3:#7C8A87;
  --line:#DBE3E1; --line-2:#C6D2CF;
  --accent:#0E5A61; --accent-ink:#0E5A61; --accent-soft:#DCEDEC;
  --c-MECH:#5B6B7A; --c-THIN:#8C6212; --c-HTC:#A03A18; --c-EAC:#1F5F8B;
  --c-REF_THIN:#6D3A62; --c-REF_EAC:#4B3E82; --c-REF_ETC:#3C6B3A;
  --shadow:0 1px 2px rgba(16,32,30,.05), 0 6px 18px rgba(16,32,30,.05);
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg:#0E1514; --surface:#16201E; --surface-2:#1B2523; --surface-3:#23302D;
    --surface-3:#232E2C;
    --ink:#E5EBE9; --ink-2:#A3B1AE; --ink-3:#74827F;
    --line:#2A3634; --line-2:#374442;
    --accent:#4FB8B0; --accent-ink:#7CD0C8; --accent-soft:#15302E;
    --c-MECH:#93A7B7; --c-THIN:#CD9B3E; --c-HTC:#DE7A50; --c-EAC:#74AED4;
    --c-REF_THIN:#C68BBA; --c-REF_EAC:#A196DA; --c-REF_ETC:#8ABB85;
    --shadow:0 1px 2px rgba(0,0,0,.3), 0 6px 18px rgba(0,0,0,.25);
  }
}
:root[data-theme="dark"] {
  --bg:#0E1514; --surface:#16201E; --surface-2:#1B2523; --surface-3:#232E2C;
  --ink:#E5EBE9; --ink-2:#A3B1AE; --ink-3:#74827F;
  --line:#2A3634; --line-2:#374442;
  --accent:#4FB8B0; --accent-ink:#7CD0C8; --accent-soft:#15302E;
  --c-MECH:#93A7B7; --c-THIN:#CD9B3E; --c-HTC:#DE7A50; --c-EAC:#74AED4;
  --c-REF_THIN:#C68BBA; --c-REF_EAC:#A196DA; --c-REF_ETC:#8ABB85;
  --shadow:0 1px 2px rgba(0,0,0,.3), 0 6px 18px rgba(0,0,0,.25);
}

*,*::before,*::after { box-sizing:border-box; }
body {
  margin:0; background:var(--bg); color:var(--ink);
  font-family:'IBM Plex Sans KR', system-ui, -apple-system, 'Malgun Gothic', sans-serif;
  font-size:15px; line-height:1.65;
  -webkit-font-smoothing:antialiased;
}
.mono { font-family:'IBM Plex Mono', ui-monospace, Menlo, monospace; font-variant-numeric:tabular-nums; }
.wrap { max-width:1120px; margin:0 auto; padding:0 24px; }

/* ── masthead ── */
.masthead { padding:52px 0 30px; border-bottom:1px solid var(--line); }
.eyebrow {
  font-family:'Archivo', system-ui, sans-serif; font-weight:600;
  font-size:11px; letter-spacing:.16em; text-transform:uppercase;
  color:var(--accent-ink);
}
h1 {
  font-family:'Archivo','IBM Plex Sans KR', system-ui, sans-serif;
  font-weight:700; font-size:clamp(30px,4.4vw,46px); line-height:1.1;
  letter-spacing:-.02em; margin:10px 0 0; text-wrap:balance;
}
.lede { color:var(--ink-2); max-width:62ch; margin:14px 0 0; font-size:15.5px; }
.meta {
  display:flex; flex-wrap:wrap; gap:8px 26px; margin-top:22px;
  font-size:12.5px; color:var(--ink-3);
}
.meta b { color:var(--ink-2); font-weight:500; }

/* ── category legend ── */
.legend { display:flex; flex-wrap:wrap; gap:7px; margin-top:22px; }
.legend button {
  display:inline-flex; align-items:center; gap:7px;
  background:var(--surface); border:1px solid var(--line); color:var(--ink-2);
  border-radius:999px; padding:5px 13px 5px 9px; font:inherit; font-size:12.5px;
  cursor:pointer; transition:border-color .12s, background .12s;
}
.legend button:hover { border-color:var(--line-2); }
.legend button[aria-pressed="true"] { background:var(--accent-soft); border-color:var(--accent); color:var(--ink); }
.legend .dot { width:9px; height:9px; border-radius:2px; flex:none; }
.legend .n { font-family:'IBM Plex Mono',monospace; font-size:11.5px; color:var(--ink-3); }

/* ── controls ── */
.controls {
  position:sticky; top:0; z-index:20; background:var(--bg);
  padding:16px 0 14px; border-bottom:1px solid var(--line);
}
.searchrow { display:flex; gap:10px; align-items:center; }
.searchrow input[type="search"] {
  flex:1; min-width:0; background:var(--surface); color:var(--ink);
  border:1.5px solid var(--line-2); border-radius:9px;
  padding:11px 14px; font:inherit; font-size:15px;
}
.searchrow input[type="search"]::placeholder { color:var(--ink-3); }
.searchrow input:focus-visible, select:focus-visible, button:focus-visible {
  outline:2px solid var(--accent); outline-offset:2px;
}
.facets { display:grid; grid-template-columns:repeat(4,1fr); gap:9px; margin-top:10px; }
@media (max-width:820px){ .facets { grid-template-columns:repeat(2,1fr); } }
.facet label {
  display:block; font-family:'Archivo',sans-serif; font-weight:600;
  font-size:10px; letter-spacing:.13em; text-transform:uppercase;
  color:var(--ink-3); margin-bottom:5px;
}
.facet select {
  width:100%; background:var(--surface); color:var(--ink);
  border:1px solid var(--line-2); border-radius:8px;
  padding:8px 10px; font:inherit; font-size:13.5px;
}
.statusrow {
  display:flex; align-items:center; justify-content:space-between; gap:14px;
  margin-top:12px; font-size:13px; color:var(--ink-2);
}
.statusrow .count b { font-family:'IBM Plex Mono',monospace; color:var(--ink); }
.ghost {
  background:none; border:1px solid var(--line-2); color:var(--ink-2);
  border-radius:7px; padding:5px 11px; font:inherit; font-size:12.5px; cursor:pointer;
}
.ghost:hover { border-color:var(--accent); color:var(--accent-ink); }

/* ── list ── */
.list { margin:22px 0 0; display:flex; flex-direction:column; gap:9px; }
.dm {
  background:var(--surface); border:1px solid var(--line); border-radius:11px;
  box-shadow:var(--shadow); overflow:hidden;
}
.dm > summary {
  list-style:none; cursor:pointer; display:grid;
  grid-template-columns:4px 76px 1fr auto; align-items:start; gap:0 16px;
  padding:0; position:relative;
}
.dm > summary::-webkit-details-marker { display:none; }
.dm .stripe { background:var(--cat); align-self:stretch; }
.dm .idcol, .dm .namecol, .dm .sidecol,
.dm .ko, .dm .en, .dm .sum { display:block; }
.dm .idcol { padding:15px 0 15px 0; }
.dm .idcol .id {
  font-family:'IBM Plex Mono',monospace; font-size:13px; font-weight:500;
  color:var(--ink-2); letter-spacing:-.02em;
}
.dm .idcol .cat {
  display:block; font-family:'Archivo',sans-serif; font-weight:600;
  font-size:9.5px; letter-spacing:.1em; text-transform:uppercase;
  color:var(--cat); margin-top:3px;
}
.dm .namecol { padding:15px 0; min-width:0; }
.dm .ko { font-size:16.5px; font-weight:600; letter-spacing:-.01em; }
.dm .en { font-size:12.5px; color:var(--ink-3); margin-top:1px; }
.dm .sum { font-size:13.5px; color:var(--ink-2); margin-top:7px; max-width:70ch; }
.dm .sidecol { padding:15px 18px 15px 0; text-align:right; white-space:nowrap; }
.dm .temp {
  display:inline-block;
  font-family:'IBM Plex Mono',monospace; font-size:12.5px;
  color:var(--ink-2); background:var(--surface-2);
  border:1px solid var(--line); border-radius:6px; padding:2px 8px;
}
.dm .chev { color:var(--ink-3); font-size:12px; margin-top:9px; }
.dm[open] .chev { transform:rotate(180deg); }
.dm .chev { display:block; transition:transform .15s; }

.tags { display:flex; flex-wrap:wrap; gap:5px; margin-top:9px; }
.tag {
  font-size:11.5px; color:var(--ink-2); background:var(--surface-2);
  border:1px solid var(--line); border-radius:5px; padding:1px 7px;
}
.tag.m { color:var(--cat); border-color:color-mix(in srgb, var(--cat) 35%, var(--line)); }

/* ── detail ── */
.body { padding:4px 22px 22px 96px; border-top:1px solid var(--line); }
@media (max-width:700px){
  .dm > summary { grid-template-columns:4px 1fr; }
  .dm .sidecol { grid-column:2; text-align:left; padding:0 16px 14px 0; }
  .dm .idcol { padding-bottom:0; }
  .body { padding:4px 18px 20px 18px; }
}
.body h3 {
  font-family:'Archivo',sans-serif; font-weight:600;
  font-size:10.5px; letter-spacing:.14em; text-transform:uppercase;
  color:var(--ink-3); margin:20px 0 8px;
}
.body ul { margin:0; padding-left:18px; }
.body li { font-size:14px; color:var(--ink-2); margin-bottom:5px; }
.body li strong { color:var(--ink); font-weight:600; }
.kv { display:grid; grid-template-columns:88px 1fr; gap:4px 14px; font-size:13.5px; }
.kv dt { color:var(--ink-3); font-size:12px; padding-top:2px; }
.kv dd { margin:0; color:var(--ink-2); }
.diff { display:flex; flex-wrap:wrap; gap:6px; }
.diff button {
  font:inherit; font-size:12.5px; cursor:pointer;
  background:var(--surface-2); border:1px solid var(--line-2);
  color:var(--ink-2); border-radius:6px; padding:3px 9px;
}
.diff button:hover { border-color:var(--accent); color:var(--accent-ink); }
details.src { margin-top:18px; }
details.src > summary {
  cursor:pointer; font-family:'Archivo',sans-serif; font-weight:600;
  font-size:10.5px; letter-spacing:.14em; text-transform:uppercase; color:var(--ink-3);
}
details.src pre {
  white-space:pre-wrap; font-family:'IBM Plex Mono',monospace;
  font-size:12px; line-height:1.7; color:var(--ink-2);
  background:var(--surface-2); border:1px solid var(--line);
  border-radius:8px; padding:14px; margin-top:10px; overflow-x:auto;
}
.empty { text-align:center; color:var(--ink-3); padding:60px 20px; font-size:14px; }

footer {
  margin-top:44px; padding:24px 0 60px; border-top:1px solid var(--line);
  font-size:12.5px; color:var(--ink-3); line-height:1.8;
}
.mark { background:var(--accent-soft); border-radius:3px; padding:0 2px; }
@media (prefers-reduced-motion:reduce){ * { transition:none !important; } }
"""

JS = """
const $ = s => document.querySelector(s);
const $$ = s => Array.from(document.querySelectorAll(s));
const state = { q:'', cats:new Set(), eq:'', mat:'', fl:'', mo:'' };

function normalize(s){ return (s||'').toLowerCase(); }

function haystack(d){
  return normalize([
    d.id, d.title_ko, d.title_en, d.abbr, d.summary_ko,
    (d.key_points||[]).join(' '), (d.keywords||[]).join(' '),
    d.materials.map(c=>L.MATERIAL[c]).join(' '),
    d.equipment.map(c=>L.EQUIPMENT[c]).join(' '),
    d.fluids.map(c=>L.FLUID[c]).join(' '),
    d.morphology.map(c=>L.MORPHOLOGY[c]).join(' ')
  ].join(' '));
}
DM.forEach(d => d._h = haystack(d));

function tempStr(t){
  if(!t) return '온도 무관';
  const [lo,hi] = t;
  if(lo!=null && hi!=null) return lo+'–'+hi+'\\u2103';
  if(lo!=null) return '≥ '+lo+'\\u2103';
  if(hi!=null) return '≤ '+hi+'\\u2103';
  return '조건부';
}

function matches(d){
  if(state.cats.size && !state.cats.has(d.category)) return false;
  if(state.eq  && !d.equipment.includes(state.eq)) return false;
  if(state.mat && !(d.materials.includes(state.mat) || d.materials.includes('ALL'))) return false;
  if(state.fl  && !d.fluids.includes(state.fl)) return false;
  if(state.mo  && !d.morphology.includes(state.mo)) return false;
  if(state.q){
    const terms = state.q.split(/\\s+/).filter(Boolean).map(normalize);
    if(!terms.every(t => d._h.includes(t))) return false;
  }
  return true;
}

const esc = s => String(s==null?'':s)
  .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');

function chips(codes, dict, cls){
  return codes.map(c => `<span class="tag ${cls||''}">${esc(dict[c]||c)}</span>`).join('');
}

function card(d){
  const conf = (d.confuse_with||[]).map(id=>{
    const o = DM.find(x=>x.id===id);
    return o ? `<button type="button" data-goto="${esc(id)}">${esc(id)} ${esc(o.title_ko)}</button>` : '';
  }).join('');
  return `
  <details class="dm" id="dm-${esc(d.id)}" style="--cat:var(--c-${d.category})">
    <summary>
      <span class="stripe"></span>
      <span class="idcol"><span class="id">${esc(d.id)}</span>
        <span class="cat">${esc(CAT_SHORT[d.category])}</span></span>
      <span class="namecol">
        <span class="ko">${esc(d.title_ko)}</span>
        <span class="en">${esc(d.title_en)}</span>
        <span class="sum">${esc(d.summary_ko)}</span>
        <span class="tags">${chips(d.materials, L.MATERIAL, 'm')}${chips(d.fluids.filter(f=>f!=='NONE'), L.FLUID)}</span>
      </span>
      <span class="sidecol">
        <span class="temp">${tempStr(d.temp_c)}</span>
        <span class="chev">▾</span>
      </span>
    </summary>
    <div class="body">
      <h3>판별 포인트</h3>
      <ul>${(d.key_points||[]).map(k=>`<li>${esc(k)}</li>`).join('')}</ul>

      <h3>조건</h3>
      <dl class="kv">
        <dt>재질</dt><dd>${d.materials.map(c=>esc(L.MATERIAL[c])).join(' · ')}${
          d.materials_note ? '<br><span style="font-size:12.5px;color:var(--ink-3)">'+esc(d.materials_note)+'</span>' : ''}</dd>
        <dt>설비</dt><dd>${d.equipment.map(c=>esc(L.EQUIPMENT[c])).join(' · ')}</dd>
        <dt>유체·환경</dt><dd>${d.fluids.map(c=>esc(L.FLUID[c])).join(' · ')}</dd>
        <dt>온도</dt><dd>${esc(tempStr(d.temp_c))}${d.temp_note?' — '+esc(d.temp_note):''}</dd>
        <dt>손상 형상</dt><dd>${d.morphology.map(c=>esc(L.MORPHOLOGY[c])).join(' · ')}</dd>
        <dt>권장 검사</dt><dd>${d.nde.map(c=>esc(L.NDE[c])).join(' · ')}</dd>
      </dl>

      ${conf ? `<h3>반드시 감별할 것</h3><div class="diff">${conf}</div>` : ''}

      <details class="src">
        <summary>API 571 원문 — Critical Factors · Appearance · Prevention · Inspection</summary>
        <pre>[Critical Factors]
${esc(d.api571.critical_factors)}

[Appearance or Morphology of Damage]
${esc(d.api571.appearance)}

[Prevention / Mitigation]
${esc(d.api571.prevention)}

[Inspection and Monitoring]
${esc(d.api571.inspection)}</pre>
      </details>
    </div>
  </details>`;
}

function render(){
  const hits = DM.filter(matches);
  $('#list').innerHTML = hits.length
    ? hits.map(card).join('')
    : '<div class="empty">조건에 맞는 손상기구가 없습니다. 필터를 완화해 보세요.</div>';
  $('#count').innerHTML = `<b>${hits.length}</b> / ${DM.length}건`;
  $$('#list [data-goto]').forEach(b => b.addEventListener('click', e=>{
    e.preventDefault();
    reset(false);
    const id = b.dataset.goto;
    $('#q').value = id; state.q = id; render();
    const el = $('#dm-'+CSS.escape(id));
    if(el){ el.open = true; el.scrollIntoView({block:'center', behavior:'smooth'}); }
  }));
}

function reset(doRender=true){
  state.q=''; state.cats.clear(); state.eq=state.mat=state.fl=state.mo='';
  $('#q').value=''; ['#f-eq','#f-mat','#f-fl','#f-mo'].forEach(s=>$(s).value='');
  $$('.legend button').forEach(b=>b.setAttribute('aria-pressed','false'));
  if(doRender) render();
}

$('#q').addEventListener('input', e => { state.q = e.target.value.trim(); render(); });
$('#f-eq').addEventListener('change', e => { state.eq = e.target.value; render(); });
$('#f-mat').addEventListener('change', e => { state.mat = e.target.value; render(); });
$('#f-fl').addEventListener('change', e => { state.fl = e.target.value; render(); });
$('#f-mo').addEventListener('change', e => { state.mo = e.target.value; render(); });
$('#reset').addEventListener('click', () => reset());
$$('.legend button').forEach(b => b.addEventListener('click', () => {
  const c = b.dataset.cat;
  if(state.cats.has(c)){ state.cats.delete(c); b.setAttribute('aria-pressed','false'); }
  else { state.cats.add(c); b.setAttribute('aria-pressed','true'); }
  render();
}));
document.addEventListener('keydown', e => {
  if(e.key === '/' && document.activeElement !== $('#q')){ e.preventDefault(); $('#q').focus(); }
  if(e.key === 'Escape' && document.activeElement === $('#q')){ reset(); $('#q').blur(); }
});

render();
"""


def opts(dct, used=None):
    items = [(k, v) for k, v in dct.items() if used is None or k in used]
    return "".join(f'<option value="{k}">{v}</option>' for k, v in items)


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    with open(KB_PATH, encoding="utf-8") as f:
        kb = json.load(f)

    used_eq = {c for e in kb for c in e["equipment"]}
    used_mat = {c for e in kb for c in e["materials"]} - {"ALL"}
    used_fl = {c for e in kb for c in e["fluids"]} - {"NONE"}
    used_mo = {c for e in kb for c in e["morphology"]}

    counts = {c: sum(1 for e in kb if e["category"] == c) for c in CAT_ORDER}
    legend = "".join(
        f'<button type="button" data-cat="{c}" aria-pressed="false">'
        f'<span class="dot" style="background:var(--c-{c})"></span>'
        f'{CAT_SHORT[c]}<span class="n">{counts[c]}</span></button>'
        for c in CAT_ORDER)

    labels = {"EQUIPMENT": EQUIPMENT, "MATERIAL": MATERIAL, "FLUID": FLUID,
              "MORPHOLOGY": MORPHOLOGY, "NDE": NDE}

    html = f"""<title>API 571 손상기구 판별집</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;600;700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>{CSS}</style>

<div class="wrap">
  <header class="masthead">
    <div class="eyebrow">API RP 571 · 2nd Edition 2011</div>
    <h1>손상기구 판별집</h1>
    <p class="lede">
      석유화학 고정설비 검사결과를 손상기구로 판정하기 위한 참조판.
      검사에서 본 것(증상)과 알고 있는 것(설비·재질·유체)으로 걸러 후보를 좁힌다.
    </p>
    <div class="meta">
      <span>손상기구 <b class="mono">{len(kb)}</b>종</span>
      <span>설비 <b class="mono">{len(used_eq)}</b>분류 · 재질 <b class="mono">{len(used_mat)}</b>분류 · 유체 <b class="mono">{len(used_fl)}</b>분류</span>
      <span>한화토탈에너지스 동력팀 설비검사</span>
    </div>
    <div class="legend">{legend}</div>
  </header>

  <div class="controls">
    <div class="searchrow">
      <input type="search" id="q" placeholder="손상기구 · 증상 · 재질 · 설비로 검색  (단축키 /)"
             aria-label="검색" autocomplete="off">
    </div>
    <div class="facets">
      <div class="facet"><label for="f-eq">설비 종류</label>
        <select id="f-eq"><option value="">전체</option>{opts(EQUIPMENT, used_eq)}</select></div>
      <div class="facet"><label for="f-mat">재질</label>
        <select id="f-mat"><option value="">전체</option>{opts(MATERIAL, used_mat)}</select></div>
      <div class="facet"><label for="f-fl">유체 · 환경</label>
        <select id="f-fl"><option value="">전체</option>{opts(FLUID, used_fl)}</select></div>
      <div class="facet"><label for="f-mo">증상 (손상 형상)</label>
        <select id="f-mo"><option value="">전체</option>{opts(MORPHOLOGY, used_mo)}</select></div>
    </div>
    <div class="statusrow">
      <span class="count" id="count"></span>
      <button type="button" class="ghost" id="reset">필터 초기화</button>
    </div>
  </div>

  <main class="list" id="list"></main>

  <footer>
    각 항목의 <b>판별 포인트</b>는 API 571 본문의 Critical Factors · Appearance ·
    Inspection 내용을 검사 현장에서 바로 확인 가능한 형태로 정리한 것이다.
    원문(영문)은 각 항목의 “API 571 원문”에서 확인할 수 있다.<br>
    본 자료는 후보를 좁히기 위한 참조판이다. 최종 판정은 검사원 · 재료기술자가
    조직검사 · 공정데이터와 함께 확정한다.
  </footer>
</div>

<script>
const DM = {json.dumps(kb, ensure_ascii=False)};
const L = {json.dumps(labels, ensure_ascii=False)};
const CAT_SHORT = {json.dumps(CAT_SHORT, ensure_ascii=False)};
{JS}
</script>
"""
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"생성: {out}  ({os.path.getsize(out)/1024:.0f} KB)")


if __name__ == "__main__":
    main()
