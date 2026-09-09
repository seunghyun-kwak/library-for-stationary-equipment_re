# -*- coding: utf-8 -*-
"""감사 결과 -> Markdown 보고서 + 브라우저용 HTML.

사용법: python src/make_report.py report/audit.json [report/]
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict

SEV_ORDER = ["HIGH", "MED", "LOW", "INFO"]
SEV_KO = {"HIGH": "중대", "MED": "보완", "LOW": "개선", "INFO": "참고"}

CODE_KO = {
    "DD_ITEM_MISSING": "Design Data 항목 누락",
    "DD_ITEM_EMPTY": "Design Data 값 공란",
    "OPCOND_INCOMPLETE": "운전조건 미완성",
    "SECTION_MISSING": "필수 절 누락",
    "SECTION_EMPTY": "필수 절 공란",
    "RESULT_EMPTY": "조치결과 공란",
    "RESULT_SECTION_MISSING": "조치결과 절 없음",
    "RESULT_ON_ISSUE": "발행문서에 조치결과 기재",
    "ITEM_CAUSE_MISSING": "항목 원인 미기재",
    "ITEM_CAUSE_MISPLACED": "항목 원인 기재 위치 오류",
    "ITEM_ACTION_MISSING": "항목 대책 미기재",
    "ITEM_ACTION_VAGUE": "항목 대책 불명확",
    "ITEM_ACTION_IN_TABLE": "표 작성으로 자동확인 불가",
    "ITEM_CAUSE_IN_TABLE": "표 작성으로 자동확인 불가",
    "ITEM_TITLE_TYPO": "항목 제목 오타",
    "CAUSE_TOO_SHORT": "원인 서술 과소",
    "CAUSE_DUPLICATES_PROBLEM": "원인이 문제점 복사",
    "CAUSE_RESTATES_PROBLEM": "원인이 현상 서술",
    "ACTION_VAGUE": "대책 불명확",
    "CUI_CAUSE_INCOMPLETE": "CUI 원인에 침투경로 없음",
    "CAPTION_MISSING": "사진 캡션 없음",
    "CAPTION_INCOMPLETE": "사진 캡션 일부 공란",
    "CAPTION_STYLE_DIFFERENT": "캡션 양식 상이",
    "NO_PHOTO": "첨부 사진 없음",
    "HEADER_MISSING": "헤더 항목 누락",
    "HEADER_EMPTY": "헤더 값 공란",
    "TAG_MISMATCH": "파일명·본문 설비 불일치",
    "DATE_MISMATCH": "파일명·본문 날짜 불일치",
    "OTHER_FORM": "다른 양식 문서",
    "READ_FAIL": "문서 읽기 실패",
    "NO_CLOSEOUT": "조치문서 미첨부",
    "REV_DUPLICATE": "개정본 중복",
    "FOLDER_MIXED_TAGS": "폴더 설비 혼재",
}


def year_of(d: dict) -> str:
    m = re.search(r"\((\d{2})\d{4}\)", d["name"])
    if m:
        return "20" + m.group(1)
    m = re.search(r"\((\d{4})-\d{2}-\d{2}\)", d["name"])
    if m:
        return m.group(1)
    m = re.search(r"(20\d{2})", d.get("date", ""))
    return m.group(1) if m else "미상"


def build_md(data: dict) -> str:
    docs = data["documents"]
    L = []
    A = L.append

    sev = data["severity_counts"]
    A("# 27TA NCR 작성 상태 점검 결과")
    A("")
    A(f"- 대상: `27TA 작업 검토_NCR (NCC, CBO)` 폴더의 NCR 문서 **{data['n_docs']}건** "
      "(전량 사내 DRM 보호, Word COM으로 본문 추출)")
    A(f"- 문서 계열: " + " · ".join(f"**{k}** {v}건" for k, v in data["families"].items()))
    A(f"- 지적 없음 **{data['n_clean']}건** ({data['n_clean']/data['n_docs']*100:.0f}%) / "
      f"중대(HIGH) 지적 포함 **{data['n_high']}건**")
    A(f"- 지적 총 {sum(sev.values())}건 — " +
      " · ".join(f"{SEV_KO[s]} {sev.get(s,0)}" for s in SEV_ORDER if sev.get(s)))
    A("")
    A("> 전체의 70%는 양식·내용이 모두 갖춰져 있다. 아래는 보완이 필요한 부분만 정리한 것이다.")
    A("")

    # ── 계열 설명
    A("## 0. 이 폴더에 섞여 있는 세 가지 양식")
    A("")
    A("| 계열 | 건수 | 특징 | 대표 |")
    A("|---|---|---|---|")
    A(f"| A 단일형 | {data['families'].get('A 단일형',0)} | 문제점 1건, Design Data 문단형 | "
      "배관·설비 Leak / CUI |")
    A(f"| B 다건형 | {data['families'].get('B 다건형',0)} | `[문제점N]` 반복, 항목별 원인·대책, "
      "Design Data 표형 | 가열로 개방검사, Flare Stack |")
    A(f"| C PM보고서 | {data['families'].get('C PM보고서',0)} | 번호 제목 양식 "
      "(Piping PM Inspection Report) | 배관 System PM |")
    A("")
    A("계열별로 필수 항목이 달라 점검 기준도 나눠 적용했다. "
      "C는 NCR 양식이 아니어서 양식 점검 대상에서 제외했다.")
    A("")

    # ── 지적 요약
    A("## 1. 지적 요약")
    A("")
    A("| 등급 | 지적 | 건수 | 내용 |")
    A("|---|---|---|---|")
    codes = defaultdict(lambda: {"n": 0, "sev": "", "msgs": Counter()})
    for d in docs:
        for f in d["findings"]:
            c = codes[f["code"]]
            c["n"] += 1
            c["sev"] = f["severity"]
            c["msgs"][f["message"]] += 1
    for code, info in sorted(codes.items(),
                             key=lambda kv: (SEV_ORDER.index(kv[1]["sev"]), -kv[1]["n"])):
        top = info["msgs"].most_common(1)[0][0]
        A(f"| {SEV_KO[info['sev']]} | {CODE_KO.get(code, code)} | {info['n']} | {top[:70]} |")
    A("")

    # ── HIGH 상세
    A("## 2. 중대 지적 (문서 보완 없이 그대로 쓰기 어려운 건)")
    A("")
    highs = [d for d in docs if any(f["severity"] == "HIGH" for f in d["findings"])]
    for d in sorted(highs, key=lambda x: x["folder"]):
        A(f"### `{d['folder']}` {d['name']}")
        A("")
        A(f"- 계열 {d['family']} / 종류 {d['doc_type']}"
          + (f" / 문제점 {d['n_items']}건" if d["n_items"] else ""))
        for f in d["findings"]:
            if f["severity"] != "HIGH":
                continue
            A(f"- **{f['message']}**"
              + (f"  \n  근거: {f['detail'][:200]}" if f["detail"] else ""))
        A("")

    # ── 양식 항목 누락
    A("## 3. Design Data 항목 누락 (보완 필요)")
    A("")
    dd = Counter()
    dd_docs = defaultdict(list)
    for d in docs:
        for f in d["findings"]:
            if f["code"] in ("DD_ITEM_MISSING", "DD_ITEM_EMPTY"):
                m = re.search(r"'([^']+)'", f["message"])
                key = m.group(1) if m else f["message"]
                dd[key] += 1
                dd_docs[key].append(f"{d['folder']}/{d['name']}")
    A("| 누락 항목 | 건수 |")
    A("|---|---|")
    for k, n in dd.most_common():
        A(f"| {k} | {n} |")
    A("")
    A("`격리가능 여부`는 운전 중 격리 가능성에 따라 보수 방법(Online Sealing / 부분교체 / "
      "차기 정수 이월)이 갈리는 항목이므로, 양식 변형에서도 빠지지 않게 할 필요가 있다.")
    A("")

    A("### 운전조건 기재 누락")
    A("")
    oc = Counter()
    for d in docs:
        for f in d["findings"]:
            if f["code"] == "OPCOND_INCOMPLETE":
                for part in ("유체(Fluid)", "온도", "압력"):
                    if part in f["message"]:
                        oc[part] += 1
    A("| 누락 | 건수 |")
    A("|---|---|")
    for k, n in oc.most_common():
        A(f"| {k} | {n} |")
    A("")
    A("`운전조건 온도 / 압력 / Fluid :` 라고 라벨은 적어두고 값 일부를 비운 사례가 대부분이다. "
      "유체 정보는 손상기구 판정의 핵심 입력이라 공란으로 두면 이후 원인 분석이 어려워진다.")
    A("")

    # ── 다건형 항목
    A("## 4. 다건형 문서의 항목별 원인·대책")
    A("")
    A("`[문제점N]`이 반복되는 개방검사형 문서에서, 항목마다 원인과 대책이 짝을 이루는지 확인했다.")
    A("")
    A("| 지적 | 건수 | 성격 |")
    A("|---|---|---|")
    for code, note in [
        ("ITEM_CAUSE_MISSING", "원인 자체가 없음 — 보완 필요"),
        ("ITEM_CAUSE_MISPLACED", "원인은 썼으나 [대책]·[문제점] 안에 섞임 — 위치만 정리하면 됨"),
        ("ITEM_ACTION_MISSING", "대책이 없음 — 보완 필요"),
        ("ITEM_ACTION_VAGUE", "대책이 '검토 필요' 수준"),
    ]:
        n = codes.get(code, {}).get("n", 0)
        if n:
            A(f"| {CODE_KO[code]} | {n} | {note} |")
    A("")

    # ── 문서 관리
    A("## 5. 문서 관리")
    A("")
    coll = data["collection_issues"]
    A(f"- **개정본 중복 {sum(1 for i in coll if i['code']=='REV_DUPLICATE')}건** — "
      "같은 폴더에 원본과 `rev.1`/`Rev.01`이 함께 있어 최신본 식별이 어렵다.")
    for i in coll:
        if i["code"] != "REV_DUPLICATE":
            continue
        A(f"  - `{i['scope']}`")
        for fn in i.get("files", []):
            A(f"    - {fn}")
    A("")

    nc = [i for i in coll if i["code"] == "NO_CLOSEOUT"]
    by_year = Counter()
    folder_year = {}
    for d in docs:
        folder_year.setdefault(d["folder"], year_of(d))
    for i in nc:
        by_year[folder_year.get(i["scope"], "미상")] += 1
    A(f"- **조치 문서 미첨부 {len(nc)}개 폴더** — 발행([NCR]) 문서만 있고 "
      "임시조치·부분조치·조치완료 문서가 없다. 연도별 분포:")
    A("")
    A("| 발행연도 | 폴더 수 |")
    A("|---|---|")
    for y, n in sorted(by_year.items()):
        A(f"| {y} | {n} |")
    A("")
    A("최근 발행분은 아직 조치 중일 수 있으므로 그 자체가 결함은 아니다. "
      "다만 오래된 연도에 남아 있는 건은 종결 여부를 확인할 필요가 있다.")
    A("")

    # ── 기타
    A("## 6. 그 밖의 개선 사항")
    A("")
    for code in ("RESULT_ON_ISSUE", "OTHER_FORM", "TAG_MISMATCH", "DATE_MISMATCH",
                 "CAPTION_STYLE_DIFFERENT", "CAPTION_MISSING", "ITEM_TITLE_TYPO",
                 "HEADER_MISSING"):
        hits = [(d, f) for d in docs for f in d["findings"] if f["code"] == code]
        if not hits:
            continue
        A(f"**{CODE_KO.get(code, code)}** ({len(hits)}건)")
        A("")
        for d, f in hits[:6]:
            A(f"- `{d['folder']}` {d['name'][:70]}  \n  {f['message'][:150]}")
        A("")

    A("## 7. 점검 방법과 한계")
    A("")
    A("- 문서는 사내 DRM으로 보호되어 있어 Word COM으로 본문·표·사진 수를 추출했다. "
      "244건 전량 읽기 성공(실패 0건).")
    A("- 규칙 기반 자동 점검이므로, 손상기구 판정이 기술적으로 옳은지는 판단하지 않았다. "
      "양식 완결성과 서술 구조만 본 것이다.")
    A("- 사진 자체의 내용은 확인하지 않았다(장수와 캡션 유무만 확인).")
    A("- 표로 작성된 항목 1건은 자동 판정을 보류했다(참고 등급).")
    A("")
    return "\n".join(L)


def build_html(data: dict) -> str:
    docs = data["documents"]
    payload = [{
        "folder": d["folder"], "name": d["name"], "family": d["family"],
        "doc_type": d["doc_type"], "title": d.get("title", ""),
        "no": d.get("no", ""), "date": d.get("date", ""),
        "n_items": d.get("n_items", 0), "n_shapes": d.get("n_shapes", 0),
        "n_pages": d.get("n_pages"),
        "findings": d["findings"],
    } for d in docs]

    css = """
:root{--bg:#F1F0EC;--surface:#fff;--surface2:#F8F7F4;--ink:#1A1917;--ink2:#55524C;
--ink3:#8A857D;--line:#DFDCD5;--line2:#CBC7BE;--accent:#7A5230;--accent-soft:#EFE7DE;
--hi:#A32B1E;--hi-bg:#FBEBE8;--med:#8A6410;--med-bg:#FBF3E0;--low:#4A6B7A;--low-bg:#EAF1F4;
--info:#5C5A72;--info-bg:#EEEDF3;--ok:#3D6B47;--ok-bg:#E8F1E9;}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]){
--bg:#141310;--surface:#1D1B18;--surface2:#242220;--ink:#E9E6E0;--ink2:#ABA69D;
--ink3:#7B766D;--line:#302D28;--line2:#3E3A34;--accent:#C79A6E;--accent-soft:#2A2119;
--hi:#E8836F;--hi-bg:#2E1B18;--med:#D9AA55;--med-bg:#2C2416;--low:#8FB4C4;--low-bg:#1A252A;
--info:#A6A3BE;--info-bg:#1F1E27;--ok:#8FBF9B;--ok-bg:#18241B;}}
:root[data-theme="dark"]{
--bg:#141310;--surface:#1D1B18;--surface2:#242220;--ink:#E9E6E0;--ink2:#ABA69D;
--ink3:#7B766D;--line:#302D28;--line2:#3E3A34;--accent:#C79A6E;--accent-soft:#2A2119;
--hi:#E8836F;--hi-bg:#2E1B18;--med:#D9AA55;--med-bg:#2C2416;--low:#8FB4C4;--low-bg:#1A252A;
--info:#A6A3BE;--info-bg:#1F1E27;--ok:#8FBF9B;--ok-bg:#18241B;}
*,*::before,*::after{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font-family:'IBM Plex Sans KR',system-ui,'Malgun Gothic',sans-serif;font-size:15px;line-height:1.62}
.mono{font-family:'IBM Plex Mono',ui-monospace,monospace;font-variant-numeric:tabular-nums}
.wrap{max-width:1080px;margin:0 auto;padding:0 22px}
header.top{padding:48px 0 26px;border-bottom:1px solid var(--line)}
.eyebrow{font-family:'Archivo',sans-serif;font-weight:600;font-size:11px;
letter-spacing:.15em;text-transform:uppercase;color:var(--accent)}
h1{font-family:'Archivo','IBM Plex Sans KR',sans-serif;font-weight:700;
font-size:clamp(28px,4vw,42px);line-height:1.12;letter-spacing:-.02em;margin:9px 0 0;text-wrap:balance}
.lede{color:var(--ink2);max-width:62ch;margin:13px 0 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:24px 0 0}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:13px 15px}
.kpi .v{font-family:'IBM Plex Mono',monospace;font-size:26px;font-weight:500;letter-spacing:-.02em}
.kpi .l{font-size:11.5px;color:var(--ink3);margin-top:2px}
.kpi.hi .v{color:var(--hi)} .kpi.ok .v{color:var(--ok)}
.controls{position:sticky;top:0;z-index:9;background:var(--bg);padding:15px 0 13px;
border-bottom:1px solid var(--line)}
.row{display:flex;gap:9px;flex-wrap:wrap;align-items:center}
input[type=search]{flex:1;min-width:200px;background:var(--surface);color:var(--ink);
border:1.5px solid var(--line2);border-radius:9px;padding:10px 13px;font:inherit}
select{background:var(--surface);color:var(--ink);border:1px solid var(--line2);
border-radius:8px;padding:9px 10px;font:inherit;font-size:13.5px}
button.chip{background:var(--surface);border:1px solid var(--line);color:var(--ink2);
border-radius:999px;padding:5px 13px;font:inherit;font-size:12.5px;cursor:pointer}
button.chip[aria-pressed=true]{background:var(--accent-soft);border-color:var(--accent);color:var(--ink)}
.count{font-size:13px;color:var(--ink2);margin-top:11px}
.count b{font-family:'IBM Plex Mono',monospace;color:var(--ink)}
.list{display:flex;flex-direction:column;gap:8px;margin:20px 0 0}
.doc{background:var(--surface);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.doc>summary{list-style:none;cursor:pointer;display:grid;
grid-template-columns:4px 1fr auto;gap:0 14px;align-items:start}
.doc>summary::-webkit-details-marker{display:none}
.doc .bar{align-self:stretch;background:var(--sev)}
.doc .mid{padding:13px 0;min-width:0}
.doc .nm{font-size:14.5px;font-weight:600;word-break:break-all}
.doc .meta{font-size:11.5px;color:var(--ink3);margin-top:3px;
font-family:'IBM Plex Mono',monospace}
.doc .right{padding:13px 16px 13px 0;text-align:right;white-space:nowrap}
.pill{display:inline-block;font-size:10.5px;font-weight:700;border-radius:5px;
padding:2px 7px;margin-left:4px}
.pill.HIGH{background:var(--hi-bg);color:var(--hi)}
.pill.MED{background:var(--med-bg);color:var(--med)}
.pill.LOW{background:var(--low-bg);color:var(--low)}
.pill.INFO{background:var(--info-bg);color:var(--info)}
.pill.OK{background:var(--ok-bg);color:var(--ok)}
.body{padding:2px 18px 18px 18px;border-top:1px solid var(--line)}
.f{display:grid;grid-template-columns:64px 1fr;gap:4px 12px;padding:9px 0;
border-bottom:1px dashed var(--line)}
.f:last-child{border-bottom:none}
.f .sv{font-family:'Archivo',sans-serif;font-weight:600;font-size:10px;
letter-spacing:.09em;text-transform:uppercase;padding-top:3px}
.f .msg{font-size:13.5px;color:var(--ink)}
.f .dt{grid-column:2;font-size:12px;color:var(--ink3);
background:var(--surface2);border-radius:6px;padding:7px 9px;margin-top:5px;
white-space:pre-wrap;word-break:break-word}
.empty{text-align:center;color:var(--ink3);padding:52px 20px;font-size:14px}
footer{margin-top:40px;padding:22px 0 56px;border-top:1px solid var(--line);
font-size:12.5px;color:var(--ink3);line-height:1.8}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
"""

    js = """
const $=s=>document.querySelector(s),$$=s=>Array.from(document.querySelectorAll(s));
const SEVKO={HIGH:'중대',MED:'보완',LOW:'개선',INFO:'참고'};
const st={q:'',sev:'',fam:'',code:''};
const esc=s=>String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;')
  .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
D.forEach(d=>{d._h=(d.folder+' '+d.name+' '+d.title+' '+d.no+' '+d.family+' '+
  d.findings.map(f=>f.code+' '+f.message+' '+(f.detail||'')).join(' ')).toLowerCase();
  d._top=['HIGH','MED','LOW','INFO'].find(s=>d.findings.some(f=>f.severity===s))||'OK';});
function ok(d){
  if(st.sev==='OK'){if(d.findings.length)return false;}
  else if(st.sev&&!d.findings.some(f=>f.severity===st.sev))return false;
  if(st.fam&&d.family!==st.fam)return false;
  if(st.code&&!d.findings.some(f=>f.code===st.code))return false;
  if(st.q&&!st.q.split(/\\s+/).every(t=>d._h.includes(t)))return false;
  return true;}
function card(d){
  const pills=['HIGH','MED','LOW','INFO'].map(s=>{
    const n=d.findings.filter(f=>f.severity===s).length;
    return n?`<span class="pill ${s}">${SEVKO[s]} ${n}</span>`:'';}).join('')
    ||'<span class="pill OK">지적 없음</span>';
  const rows=d.findings.map(f=>`<div class="f">
    <span class="sv" style="color:var(--${f.severity.toLowerCase()})">${SEVKO[f.severity]}</span>
    <span class="msg">${esc(f.message)}</span>
    ${f.detail?`<span class="dt">${esc(f.detail)}</span>`:''}</div>`).join('')
    ||'<div class="empty" style="padding:22px">양식·내용 점검 항목을 모두 충족합니다.</div>';
  return `<details class="doc" style="--sev:var(--${d._top==='OK'?'ok':d._top.toLowerCase()})">
    <summary><span class="bar"></span>
      <span class="mid"><span class="nm">${esc(d.name)}</span>
        <span class="meta">${esc(d.folder)} · ${esc(d.family)} · ${esc(d.doc_type)}${
        d.n_items?' · 문제점 '+d.n_items+'건':''} · 사진 ${d.n_shapes}장${
        d.n_pages?' · '+d.n_pages+'p':''}</span></span>
      <span class="right">${pills}</span></summary>
    <div class="body">${rows}</div></details>`;}
function render(){
  const hits=D.filter(ok);
  $('#list').innerHTML=hits.length?hits.map(card).join(''):
    '<div class="empty">조건에 맞는 문서가 없습니다.</div>';
  $('#count').innerHTML=`<b>${hits.length}</b> / ${D.length}건`;}
$('#q').addEventListener('input',e=>{st.q=e.target.value.trim().toLowerCase();render()});
$('#f-fam').addEventListener('change',e=>{st.fam=e.target.value;render()});
$('#f-code').addEventListener('change',e=>{st.code=e.target.value;render()});
$$('.chip').forEach(b=>b.addEventListener('click',()=>{
  const v=b.dataset.sev;
  $$('.chip').forEach(x=>x.setAttribute('aria-pressed','false'));
  if(st.sev===v){st.sev=''}else{st.sev=v;b.setAttribute('aria-pressed','true')}
  render()}));
document.addEventListener('keydown',e=>{
  if(e.key==='/'&&document.activeElement!==$('#q')){e.preventDefault();$('#q').focus()}});
render();
"""

    sev = data["severity_counts"]
    codes = Counter(f["code"] for d in docs for f in d["findings"])
    code_opts = "".join(
        f'<option value="{c}">{CODE_KO.get(c, c)} ({n})</option>'
        for c, n in codes.most_common())
    fams = "".join(f'<option value="{k}">{k} ({v})</option>'
                   for k, v in data["families"].items())
    chips = "".join(
        f'<button class="chip" data-sev="{s}" aria-pressed="false">'
        f'{SEV_KO[s]} {sev.get(s,0)}</button>'
        for s in SEV_ORDER if sev.get(s))

    return f"""<title>27TA NCR 점검 결과</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>{css}</style>
<div class="wrap">
  <header class="top">
    <div class="eyebrow">27TA 작업 검토 · NCC / CBO</div>
    <h1>NCR 작성 상태 점검</h1>
    <p class="lede">NCR 문서 {data['n_docs']}건을 양식 완결성과 서술 구조 기준으로 점검한 결과.
      문서마다 지적 사항과 그 근거를 함께 볼 수 있다.</p>
    <div class="kpis">
      <div class="kpi ok"><div class="v">{data['n_clean']}</div>
        <div class="l">지적 없음 ({data['n_clean']/data['n_docs']*100:.0f}%)</div></div>
      <div class="kpi hi"><div class="v">{data['n_high']}</div>
        <div class="l">중대 지적 포함 문서</div></div>
      <div class="kpi"><div class="v">{sum(sev.values())}</div>
        <div class="l">지적 총계</div></div>
      <div class="kpi"><div class="v">{len([i for i in data['collection_issues'] if i['code']=='NO_CLOSEOUT'])}</div>
        <div class="l">조치문서 없는 폴더</div></div>
    </div>
  </header>

  <div class="controls">
    <div class="row">
      <input type="search" id="q" placeholder="설비 · 폴더 · 지적 내용 검색  (단축키 /)" autocomplete="off">
      <select id="f-fam"><option value="">전체 계열</option>{fams}</select>
      <select id="f-code"><option value="">전체 지적</option>{code_opts}</select>
    </div>
    <div class="row" style="margin-top:9px">{chips}
      <button class="chip" data-sev="OK" aria-pressed="false">지적 없음</button></div>
    <div class="count" id="count"></div>
  </div>

  <main class="list" id="list"></main>

  <footer>
    사내 DRM 보호 문서를 Word COM으로 읽어 본문·표·사진 수를 추출한 뒤 규칙 기반으로 점검했다
    (244건 전량 읽기 성공). 손상기구 판정이 기술적으로 옳은지는 판단하지 않았고,
    양식 완결성과 서술 구조만 확인한 결과다. 사진 내용은 확인하지 않았다.
  </footer>
</div>
<script>
const D = {json.dumps(payload, ensure_ascii=False)};
{js}
</script>
"""


def main() -> None:
    src = sys.argv[1]
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(src)
    data = json.load(open(src, encoding="utf-8"))

    os.makedirs(outdir, exist_ok=True)
    md = os.path.join(outdir, "NCR_점검결과.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write(build_md(data))
    print("생성:", md)

    html = os.path.join(outdir, "ncr_audit.html")
    with open(html, "w", encoding="utf-8") as f:
        f.write(build_html(data))
    print("생성:", html, f"({os.path.getsize(html)/1024:.0f} KB)")


if __name__ == "__main__":
    main()
