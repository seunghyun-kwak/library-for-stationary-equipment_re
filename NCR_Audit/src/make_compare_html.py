# -*- coding: utf-8 -*-
"""대조 결과 -> 브라우저용 HTML (요약 + 사례별 조회).

사용법: python src/make_compare_html.py report/compare.json report/compare.html
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(_HERE)),
                                "API571_KB", "src"))

VERDICT = {
    "일치": ("ok", "엔진 1순위와 동일"),
    "상위권": ("ok2", "엔진 2~3순위"),
    "하위권": ("warn", "엔진 4순위 이하 — 서술이 기구를 좁히지 못함"),
    "엔진제외": ("bad", "엔진이 재질·온도로 배제"),
    "범위밖": ("na", "API 571 손상기구 아님"),
    "대조불가": ("na", "원인 매핑 실패"),
    "원인미기재": ("na", "추정원인 없음"),
}

CSS = """
:root{--bg:#F0F1EE;--surface:#fff;--surface2:#F7F8F5;--ink:#171A16;--ink2:#4F5449;
--ink3:#848979;--line:#DEE0D8;--line2:#C8CBBF;--accent:#3F6B4A;--accent-soft:#E4EDE5;
--ok:#2F6B45;--ok-bg:#E5F0E8;--ok2:#4C7A8C;--ok2-bg:#E6EFF3;
--warn:#8A6410;--warn-bg:#FAF2DE;--bad:#A32B1E;--bad-bg:#FBEAE7;
--na:#6A6E60;--na-bg:#EEEFE9;}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]){
--bg:#12140F;--surface:#1B1E17;--surface2:#22261D;--ink:#E7E9E0;--ink2:#A8AC9C;
--ink3:#787C6C;--line:#2C3025;--line2:#3A3F31;--accent:#8DBE9B;--accent-soft:#1E2A20;
--ok:#8DBE9B;--ok-bg:#1A2620;--ok2:#8FB6C6;--ok2-bg:#1A242A;
--warn:#D6A94F;--warn-bg:#2A2415;--bad:#E88472;--bad-bg:#2C1A17;
--na:#9A9E8E;--na-bg:#22251D;}}
:root[data-theme="dark"]{
--bg:#12140F;--surface:#1B1E17;--surface2:#22261D;--ink:#E7E9E0;--ink2:#A8AC9C;
--ink3:#787C6C;--line:#2C3025;--line2:#3A3F31;--accent:#8DBE9B;--accent-soft:#1E2A20;
--ok:#8DBE9B;--ok-bg:#1A2620;--ok2:#8FB6C6;--ok2-bg:#1A242A;
--warn:#D6A94F;--warn-bg:#2A2415;--bad:#E88472;--bad-bg:#2C1A17;
--na:#9A9E8E;--na-bg:#22251D;}
*,*::before,*::after{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font-family:'IBM Plex Sans KR',system-ui,'Malgun Gothic',sans-serif;font-size:15px;line-height:1.65}
.mono{font-family:'IBM Plex Mono',ui-monospace,monospace;font-variant-numeric:tabular-nums}
.wrap{max-width:1060px;margin:0 auto;padding:0 22px}
header.top{padding:46px 0 26px;border-bottom:1px solid var(--line)}
.eyebrow{font-family:'Archivo',sans-serif;font-weight:600;font-size:11px;
letter-spacing:.15em;text-transform:uppercase;color:var(--accent)}
h1{font-family:'Archivo','IBM Plex Sans KR',sans-serif;font-weight:700;
font-size:clamp(27px,3.9vw,40px);line-height:1.13;letter-spacing:-.02em;margin:9px 0 0;text-wrap:balance}
.lede{color:var(--ink2);max-width:64ch;margin:13px 0 0}
h2{font-family:'Archivo','IBM Plex Sans KR',sans-serif;font-weight:700;font-size:20px;
margin:38px 0 4px;letter-spacing:-.01em}
h2 .n{color:var(--accent);font-family:'IBM Plex Mono',monospace;font-size:15px;margin-right:8px}
p{margin:10px 0}
.bars{display:flex;flex-direction:column;gap:7px;margin:22px 0 0}
.brow{display:grid;grid-template-columns:78px 1fr 92px;gap:11px;align-items:center;font-size:13px}
.brow .lab{text-align:right;color:var(--ink2);font-weight:600}
.brow .track{background:var(--surface);border:1px solid var(--line);border-radius:6px;
height:24px;overflow:hidden}
.brow .fill{height:100%;display:block}
.brow .val{font-family:'IBM Plex Mono',monospace;color:var(--ink3);font-size:12px}
.f-ok{background:var(--ok)} .f-ok2{background:var(--ok2)}
.f-warn{background:var(--warn)} .f-bad{background:var(--bad)} .f-na{background:var(--na)}
.callout{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);
border-radius:0 10px 10px 0;padding:15px 18px;margin:20px 0}
.callout.hot{border-left-color:var(--bad)}
.callout h3{margin:0 0 8px;font-size:16px}
table.kv{width:100%;border-collapse:collapse;font-size:13.5px;margin:12px 0}
table.kv th,table.kv td{text-align:left;padding:7px 9px;border-bottom:1px solid var(--line);
vertical-align:top}
table.kv th{color:var(--ink3);font-weight:600;white-space:nowrap;width:150px}
table.kv td b{color:var(--bad)}
.split{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:14px 0}
@media(max-width:700px){.split{grid-template-columns:1fr}}
.half{background:var(--surface2);border:1px solid var(--line);border-radius:9px;padding:12px 14px}
.half h4{margin:0 0 6px;font-size:13.5px;color:var(--ink)}
.half ul{margin:0;padding-left:17px;font-size:13px;color:var(--ink2)}
.dist{display:flex;flex-direction:column;gap:5px;margin:14px 0}
.drow{display:grid;grid-template-columns:1fr 54px;gap:9px;align-items:center;font-size:13.5px}
.drow .b{background:var(--accent-soft);border-radius:5px;padding:3px 9px;position:relative}
.drow .b i{position:absolute;inset:0;background:var(--accent);opacity:.22;border-radius:5px}
.drow .b span{position:relative}
.drow .c{font-family:'IBM Plex Mono',monospace;color:var(--ink3);font-size:12.5px;text-align:right}
.controls{position:sticky;top:0;z-index:9;background:var(--bg);padding:14px 0 12px;
border-bottom:1px solid var(--line);margin-top:34px}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
input[type=search]{flex:1;min-width:190px;background:var(--surface);color:var(--ink);
border:1.5px solid var(--line2);border-radius:9px;padding:10px 13px;font:inherit}
select{background:var(--surface);color:var(--ink);border:1px solid var(--line2);
border-radius:8px;padding:9px 10px;font:inherit;font-size:13.5px}
.count{font-size:13px;color:var(--ink2);margin-top:10px}
.count b{font-family:'IBM Plex Mono',monospace;color:var(--ink)}
.cases{display:flex;flex-direction:column;gap:7px;margin:18px 0 0}
.case{background:var(--surface);border:1px solid var(--line);border-radius:9px;padding:12px 14px}
.case .hd{display:flex;gap:9px;align-items:baseline;flex-wrap:wrap}
.tag{font-family:'IBM Plex Mono',monospace;font-size:11.5px;color:var(--ink3)}
.badge{font-size:10.5px;font-weight:700;border-radius:5px;padding:2px 8px}
.b-ok{background:var(--ok-bg);color:var(--ok)} .b-ok2{background:var(--ok2-bg);color:var(--ok2)}
.b-warn{background:var(--warn-bg);color:var(--warn)} .b-bad{background:var(--bad-bg);color:var(--bad)}
.b-na{background:var(--na-bg);color:var(--na)}
.case .nm{font-size:13.5px;font-weight:600;word-break:break-all}
.case .grid{display:grid;grid-template-columns:66px 1fr;gap:3px 11px;margin-top:8px;font-size:12.5px}
.case .grid dt{color:var(--ink3)}
.case .grid dd{margin:0;color:var(--ink2)}
table.lst{width:100%;border-collapse:collapse;font-size:12.5px}
table.lst th{background:var(--surface2);text-align:left;padding:7px 8px;
border-bottom:2px solid var(--line2);color:var(--ink2);white-space:nowrap;font-weight:600}
table.lst td{padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
table.lst tr.hot td{background:var(--bad-bg)}
table.lst tr:hover td{background:var(--accent-soft)}
.empty{text-align:center;color:var(--ink3);padding:46px 20px;font-size:14px}
footer{margin-top:40px;padding:22px 0 54px;border-top:1px solid var(--line);
font-size:12.5px;color:var(--ink3);line-height:1.8}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = """
const $=s=>document.querySelector(s);
const st={q:'',v:'',dm:''};
const esc=s=>String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;')
  .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
R.forEach(r=>{r._h=(r.folder+' '+r.name+' '+r.item+' '+r.cause+' '+r.problem+' '+
  (r.ncr_dm_id||'')+' '+r.engine.map(e=>e.id+e.title_ko).join(' ')).toLowerCase();});
function ok(r){
  if(st.v&&r.verdict!==st.v)return false;
  if(st.dm&&r.ncr_dm_id!==st.dm)return false;
  if(st.q&&!st.q.split(/\\s+/).every(t=>r._h.includes(t)))return false;
  return true;}
function card(r){
  const [cls,note]=VD[r.verdict]||['na',''];
  const eng=r.engine.slice(0,3).map((e,i)=>
    `${i+1}. ${esc(e.id)} ${esc(e.title_ko)} <span class="tag">${e.score}점</span>`).join('<br>');
  return `<div class="case">
    <div class="hd"><span class="badge b-${cls}">${esc(r.verdict)}</span>
      <span class="tag">${esc(r.folder)}</span>
      <span class="nm">${esc(r.name)}</span></div>
    ${r.item?`<div class="tag" style="margin-top:4px">${esc(r.item)}</div>`:''}
    <dl class="grid">
      <dt>NCR 원인</dt><dd>${r.ncr_dm_id?`<b>${esc(r.ncr_dm_id)}</b> — `:''}${esc(r.cause)||'(없음)'}</dd>
      <dt>엔진 후보</dt><dd>${eng||'(없음)'}</dd>
      <dt>판정</dt><dd>${esc(r.why)}</dd>
      <dt>입력</dt><dd class="tag">재질 ${esc((r.inputs.materials||[]).join(',')||'-')} ·
        유체 ${esc((r.inputs.fluids||[]).join(',')||'-')} ·
        온도 ${r.inputs.temp_c==null?'-':r.inputs.temp_c+'℃'}</dd>
    </dl></div>`;}
function render(){
  const hits=R.filter(ok);
  $('#cases').innerHTML=hits.length?hits.map(card).join(''):
    '<div class="empty">조건에 맞는 사례가 없습니다.</div>';
  $('#count').innerHTML=`<b>${hits.length}</b> / ${R.length}건`;}
$('#q').addEventListener('input',e=>{st.q=e.target.value.trim().toLowerCase();render()});
$('#f-v').addEventListener('change',e=>{st.v=e.target.value;render()});
$('#f-dm').addEventListener('change',e=>{st.dm=e.target.value;render()});
document.addEventListener('keydown',e=>{
  if(e.key==='/'&&document.activeElement!==$('#q')){e.preventDefault();$('#q').focus()}});
render();
"""


def load_titles():
    try:
        import dm_screener as dm
        return {e["id"]: e["title_ko"] for e in dm.load_kb()}
    except Exception:
        return {}


OUT_KO = {
    "OUT:부품열화": "밸브·가스켓·패킹 등 부품 열화",
    "OUT:제작시공결함": "제작·시공 결함",
    "OUT:구조물": "구조물·기초",
    "OUT:체결이탈": "체결·고정 이탈",
    "OUT:외력간섭": "외력·간섭",
    "OUT:동파": "동파·동결",
    "OUT:운전조작": "운전·취급",
}


def main() -> None:
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "compare.html"
    data = json.load(open(src, encoding="utf-8"))
    rows = data["rows"]
    T = load_titles()

    vc = Counter(r["verdict"] for r in rows)
    comparable = sum(vc.get(k, 0) for k in ("일치", "상위권", "하위권", "엔진제외"))
    top3 = vc.get("일치", 0) + vc.get("상위권", 0)

    bars = []
    for v in ("일치", "상위권", "하위권", "엔진제외", "범위밖", "대조불가", "원인미기재"):
        n = vc.get(v, 0)
        if not n:
            continue
        cls = VERDICT[v][0]
        pct = n / len(rows) * 100
        bars.append(
            f'<div class="brow"><span class="lab">{v}</span>'
            f'<span class="track"><i class="fill f-{cls}" style="width:{pct:.1f}%"></i></span>'
            f'<span class="val">{n}건 · {pct:.0f}%</span></div>')

    cd = Counter(r["primary_dm"] for r in rows if r["primary_dm"])
    mx = max(cd.values()) if cd else 1
    dist = []
    for k, n in cd.most_common(14):
        name = OUT_KO.get(k) or f"{k} {T.get(k,'')}"
        dist.append(f'<div class="drow"><span class="b"><i style="width:{n/mx*100:.0f}%"></i>'
                    f'<span>{name}</span></span><span class="c">{n}</span></div>')

    lc = [r for r in rows if r.get("ncr_dm_id") == "4.2.14"
          and r["engine"] and r["engine"][0]["id"] == "4.3.6"]
    lc_folders = sorted({r["folder"] for r in lc})

    # ── 응축수 계통 사례 목록 (list_condensate 와 같은 로직을 재사용)
    import list_condensate as lcmod
    ext = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(src))),
                       "data", "ncr_extract.jsonl")
    detail, _sel, repeats = lcmod.collect(src, ext)
    n_case = len(detail)

    zc = Counter(d["zone"] for d in detail if d["zone"] != "-")
    zc["미기재"] = sum(1 for d in detail if d["zone"] == "-")
    zmax = max(zc.values()) if zc else 1
    ZNOTE = {"하부": "응축수 고임 — 탄산·산소 부식 우선 검토",
             "상부": "증기 충돌면 — 침식에 부합",
             "하부·상부": "두 기구 병존 가능",
             "측면": "판단 보류",
             "미기재": "시계방향이 소견에 없음 — 기록 보완 필요"}
    zone_bars = "".join(
        f'<div class="drow"><span class="b"><i style="width:{n/zmax*100:.0f}%"></i>'
        f'<span>{k} — {ZNOTE.get(k,"")}</span></span>'
        f'<span class="c">{n}</span></div>'
        for k, n in sorted(zc.items(), key=lambda kv: -kv[1]) if n)

    rec_lines = []
    n_recur = 0
    for key, info in sorted(repeats.items()):
        if not info["recurrent"]:
            continue
        n_recur += 1
        seq = " → ".join(f'{d["date"] or "?"} (<code>{d["folder"]}</code>)'
                         for d in sorted(info["items"],
                                         key=lambda x: re.sub(r"[^\d]", "", x["date"])))
        rec_lines.append(f"<li><b>{key}</b> — {seq}</li>")
    recur_block = ""
    if rec_lines:
        recur_block = (
            '<div class="callout hot" style="margin-top:18px">'
            f'<h3>같은 라인이 다시 누설된 건 {n_recur}건</h3>'
            '<ul style="margin:6px 0 8px;padding-left:19px;font-size:13.5px">'
            + "".join(rec_lines) + "</ul>"
            '<p style="font-size:13.5px;margin:0">임시조치(Online Sealing · Wrapping)만으로는 '
            '재발이 잡히지 않았다는 직접 증거다. 원인이 확정되지 않은 상태에서 같은 조치를 '
            '반복하고 있을 가능성이 크다.</p></div>')

    def _esc(s):
        return (str(s or "").replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;"))

    case_rows = "".join(
        f'<tr class="{"hot" if "하부" in d["zone"] else ""}">'
        f'<td>{i}</td><td class="mono">{_esc(d["folder"])}</td>'
        f'<td>{_esc(d["line"][:34])}</td><td>{_esc(d["svc"] or "-")}</td>'
        f'<td class="mono">{_esc(d["temp"])}</td><td>{_esc(d["fittings"][:30])}</td>'
        f'<td class="mono">{_esc(d["clock"])}</td><td>{_esc(d["zone"])}</td>'
        f'<td>{_esc(d["status"].replace("발행 + ", ""))}</td></tr>'
        for i, d in enumerate(
            sorted(detail, key=lambda x: (x["zone"] == "-", x["zone"] != "하부",
                                          x["folder"])), 1))

    dm_opts = "".join(
        f'<option value="{k}">{OUT_KO.get(k) or (k + " " + T.get(k, ""))} ({n})</option>'
        for k, n in cd.most_common())
    v_opts = "".join(f'<option value="{v}">{v} ({vc[v]})</option>'
                     for v in VERDICT if vc.get(v))

    payload = [{
        "folder": r["folder"], "name": r["name"], "item": r["item"],
        "cause": r["cause"], "problem": r["problem"][:200],
        "ncr_dm_id": r.get("ncr_dm_id") or r.get("primary_dm"),
        "engine": r["engine"][:3], "verdict": r["verdict"], "why": r["why"],
        "inputs": r["inputs"],
    } for r in rows]

    html = f"""<title>NCR 원인 대조 결과</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>{CSS}</style>
<div class="wrap">
  <header class="top">
    <div class="eyebrow">27TA NCR · API RP 571 대조</div>
    <h1>NCR이 쓴 원인과 API 571이 지목하는 기구</h1>
    <p class="lede">NCR의 <b>추정원인</b>과, 같은 사례의 <b>문제점(관찰 사실)만</b> 판정 엔진에
      넣어 얻은 손상기구 후보를 맞춰 봤다. 엔진에 원인을 알려주지 않았으므로 두 판단이
      독립적으로 같은 곳을 가리키는지 볼 수 있다.</p>
    <div class="bars">{''.join(bars)}</div>
    <p style="font-size:13.5px;color:var(--ink2);margin-top:16px">
      API 571 손상기구로 대조 가능한 <b>{comparable}건</b> 중
      엔진 상위 3순위 안에서 일치한 것이 <b>{top3}건 ({top3/comparable*100:.0f}%)</b>.
    </p>
  </header>

  <h2><span class="n">01</span>NCR이 지목한 손상기구</h2>
  <p>침식 · 내화물 열화 · 진동 피로 · CUI 네 가지가 대부분이다. 손상 유형이 뚜렷하게 반복된다.</p>
  <div class="dist">{''.join(dist)}</div>

  <h2><span class="n">02</span>가장 큰 갈림 — 응축수 배관 누설</h2>
  <div class="callout hot">
    <h3>{len(lc)}건 · {len(lc_folders)}개 사례에서 원인 해석이 갈렸다</h3>
    <table class="kv">
      <tr><th>대상</th><td>LC(저압 응축수) · BB(보일러 블로우다운) 배관, 100~150℃</td></tr>
      <tr><th>관찰</th><td>Elbow 등부위 · Branch Joint 하부 · Socket 용접부에 다수 Pinhole / 관통</td></tr>
      <tr><th>NCR 원인</th><td>Saturated Steam(Two Phase) Flow Attack → 내부 Erosion (4.2.14)</td></tr>
      <tr><th>엔진 1순위</th><td>4.3.6 CO2 부식 (응축수 배관의 대표 감육 기구, 149℃ 이하)</td></tr>
      <tr><th>CO2 · pH · 용존산소 · 중화아민 언급</th><td><b>{len(lc)}건 중 0건</b></td></tr>
    </table>
    <p style="font-size:13.5px;margin-bottom:0">두 해석 모두 성립할 수 있다.
      손상 <b>위치</b>(분기부·엘보 등부위)는 침식을, 손상 <b>형상</b>(다수 Pinhole)과
      <b>유체</b>(응축수)는 탄산 부식을 지지한다. 문제는 32개 사례가 반복되는데
      응축수 수질 관점의 검토 기록이 전혀 없다는 점이다.</p>
  </div>
  <div class="split">
    <div class="half"><h4>원인이 침식이라면</h4>
      <ul><li>형상·유동 개선, 재질 상향, 두께 보강</li><li>손상 배관별 개별 대응</li></ul></div>
    <div class="half"><h4>원인이 탄산 부식이라면</h4>
      <ul><li>응축수 pH·CO2 관리, 중화아민 주입, 탈기</li><li>복수 계통 전체 대응</li></ul></div>
  </div>
  <p><b>권고</b> — 반복 구간의 응축수 pH·CO2·용존산소를 한 번 분석해 감별할 것.
    침식이면 분기부 직하류에 국부 집중되고, 탄산 부식이면 배관 하부(6시 방향)를 따라 넓게 나타난다.</p>

  <h2><span class="n">03</span>나머지 순위 차이의 공통 원인</h2>
  <p>가열로 다건형 문서는 Design Data에 <b>항목별 운전온도·유체가 없다</b>.
    코일 · 내화물 · 버너팁 · 지지대가 한 문서에 들어 있는데 조건은 문서 단위로만 적혀 있어서,
    엔진도 사람도 항목별로 기구를 좁힐 근거가 부족하다.
    이 유형에서는 NCR의 판단(고온 산화, 열피로 등)이 대체로 타당했다.</p>

  <h2><span class="n">04</span>엔진이 배제한 건은 모두 엔진 쪽 한계였다</h2>
  <p>재질·온도 조건으로 배제된 건들을 확인한 결과 <b>NCR 판단이 틀린 사례는 없었다.</b>
    보냉 배관 CUI(-37℃), Bellows 외면 SCC(49℃), 스팀 트레이싱 접촉 SCC(23℃)처럼
    <b>국부·간헐 조건</b>을 엔진의 온도 게이트가 반영하지 못한 것이었다.
    이번에 엔진을 수정했다 — 온도 범위를 벗어나도 배제하지 않고 감점만 하는
    기구(CUI · 대기부식 · 염화물 SCC)를 지정하고, 육안으로 검출되지 않는
    야금학적 기구가 육안 소견에서 상위로 올라오지 않게 했다.</p>

  <h2><span class="n">05</span>응축수 계통 사례 목록 — 감별 대상</h2>
  <p>위 갈림에 해당하는 <b>{n_case}개 사례</b>다. 문서에 기록된 <b>손상부 시계방향</b>이
    가장 실용적인 단서다. 배관 <b>하부(4~8시)</b> 는 응축수가 고이는 쪽이라 탄산·산소 부식에서
    전형적이고, <b>상부(10~2시)</b> 는 2상류 증기가 때리는 쪽이라 침식에 부합한다.</p>
  <div class="dist">{zone_bars}</div>
  {recur_block}
  <div style="overflow-x:auto;margin-top:16px">
  <table class="lst">
    <thead><tr><th>#</th><th>폴더</th><th>라인</th><th>계통</th><th>온도</th>
      <th>손상 부위</th><th>시계</th><th>구역</th><th>조치</th></tr></thead>
    <tbody>{case_rows}</tbody>
  </table>
  </div>
  <p style="font-size:13px;color:var(--ink3);margin-top:10px">
    <b>확인 순서</b> — ① 하부 손상 기록 건의 응축수 pH · CO2 · 용존산소 분석
    ② 중화아민 주입량 · 탈기기 성능 ③ 손상부 RT 프로파일로 6시 방향 연속 감육 유무
    ④ 스팀 트랩 작동 불량으로 2상류가 생기는 구간인지 확인
  </p>

  <h2><span class="n">06</span>사례별 조회</h2>
  <div class="controls">
    <div class="row">
      <input type="search" id="q" placeholder="설비 · 폴더 · 원인 · 기구로 검색  (단축키 /)" autocomplete="off">
      <select id="f-v"><option value="">전체 결과</option>{v_opts}</select>
      <select id="f-dm"><option value="">전체 기구</option>{dm_opts}</select>
    </div>
    <div class="count" id="count"></div>
  </div>
  <div class="cases" id="cases"></div>

  <footer>
    엔진 입력은 문제점 서술 + Design Data(재질·온도·유체) + 설비종류뿐이며, NCR이 쓴 원인은 넣지 않았다.
    NCR 원인은 어휘 규칙으로 손상기구에 매핑했고, 다건형 문서는 '무엇이 손상됐는지'(항목 제목)와
    '왜'(원인 문장)를 합쳐 판단했다. 매핑 실패 {vc.get('대조불가',0)}건과
    원인 미기재 {vc.get('원인미기재',0)}건은 대조에서 제외했다.<br>
    <b>이 대조는 어느 쪽이 옳은지 판정하지 않는다.</b> 두 판단이 갈리는 지점을 찾는 것이 목적이고,
    확정은 조직검사 · 수질분석 · 형상 재확인으로 해야 한다.
  </footer>
</div>
<script>
const R = {json.dumps(payload, ensure_ascii=False)};
const VD = {json.dumps({k: list(v) for k, v in VERDICT.items()}, ensure_ascii=False)};
{JS}
</script>
"""
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"생성: {out} ({os.path.getsize(out)/1024:.0f} KB)")


if __name__ == "__main__":
    main()
