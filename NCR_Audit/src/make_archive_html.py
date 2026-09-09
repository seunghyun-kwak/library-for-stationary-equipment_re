# -*- coding: utf-8 -*-
"""아카이브 분석 + 지적·수정안 -> 브라우저용 HTML 한 장.

사용법:
  python src/make_archive_html.py <portfolio.json> <audit.json|jsonl> <출력.html>
                                  [audit_summary.json]
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import citations as CIT
from corrections import FIX, FIX_COLL, load_audit
from ncr_taxonomy import PLANT

CSS = """
:root{--bg:#EFEEEA;--surface:#fff;--s2:#F7F6F2;--ink:#181713;--ink2:#514E45;
--ink3:#8B877B;--line:#DCD9D0;--line2:#C4C0B4;--acc:#8A5A2B;--acc-s:#F1E8DE;
--hi:#A32B1E;--hi-b:#FBEAE7;--med:#8A6410;--med-b:#FAF2DE;--low:#4A6B7A;--low-b:#E9F0F4;
--ok:#3D6B47;--ok-b:#E7F0E9;--na:#6C6A60;--na-b:#EDECE6;}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]){
--bg:#14130F;--surface:#1C1B16;--s2:#23221C;--ink:#EAE8E1;--ink2:#ACA89C;
--ink3:#7C786C;--line:#2E2C25;--line2:#3C3A31;--acc:#C9975F;--acc-s:#2A2118;
--hi:#E8836F;--hi-b:#2E1B18;--med:#D6A94F;--med-b:#2B2415;--low:#8FB4C4;--low-b:#1A252A;
--ok:#8DBE9B;--ok-b:#18241B;--na:#9C998E;--na-b:#23221C;}}
:root[data-theme="dark"]{
--bg:#14130F;--surface:#1C1B16;--s2:#23221C;--ink:#EAE8E1;--ink2:#ACA89C;
--ink3:#7C786C;--line:#2E2C25;--line2:#3C3A31;--acc:#C9975F;--acc-s:#2A2118;
--hi:#E8836F;--hi-b:#2E1B18;--med:#D6A94F;--med-b:#2B2415;--low:#8FB4C4;--low-b:#1A252A;
--ok:#8DBE9B;--ok-b:#18241B;--na:#9C998E;--na-b:#23221C;}
*,*::before,*::after{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font-family:'IBM Plex Sans KR',system-ui,'Malgun Gothic',sans-serif;font-size:15px;line-height:1.66}
.mono{font-family:'IBM Plex Mono',ui-monospace,monospace;font-variant-numeric:tabular-nums}
.wrap{max-width:1080px;margin:0 auto;padding:0 22px}
header.top{padding:46px 0 26px;border-bottom:1px solid var(--line)}
.eyebrow{font-family:'Archivo',sans-serif;font-weight:600;font-size:11px;
letter-spacing:.15em;text-transform:uppercase;color:var(--acc)}
h1{font-family:'Archivo','IBM Plex Sans KR',sans-serif;font-weight:700;
font-size:clamp(27px,3.9vw,40px);line-height:1.12;letter-spacing:-.02em;margin:9px 0 0;text-wrap:balance}
.lede{color:var(--ink2);max-width:64ch;margin:13px 0 0}
h2{font-family:'Archivo','IBM Plex Sans KR',sans-serif;font-weight:700;font-size:20px;
margin:40px 0 6px;letter-spacing:-.01em}
h2 .n{color:var(--acc);font-family:'IBM Plex Mono',monospace;font-size:15px;margin-right:9px}
h3{font-size:16px;margin:22px 0 6px}
p{margin:10px 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:24px 0 0}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:13px 15px}
.kpi .v{font-family:'IBM Plex Mono',monospace;font-size:25px;font-weight:500;letter-spacing:-.02em}
.kpi .l{font-size:11.5px;color:var(--ink3);margin-top:2px}
.bars{display:flex;flex-direction:column;gap:6px;margin:16px 0}
.brow{display:grid;grid-template-columns:190px 1fr 78px;gap:10px;align-items:center;font-size:13px}
.brow .lab{text-align:right;color:var(--ink2)}
.brow .tr{background:var(--surface);border:1px solid var(--line);border-radius:5px;height:20px;overflow:hidden}
.brow .fl{height:100%;display:block;background:var(--acc);opacity:.8}
.brow .fl.hot{background:var(--hi)}
.brow .v{font-family:'IBM Plex Mono',monospace;font-size:12px;color:var(--ink3)}
table{width:100%;border-collapse:collapse;font-size:13px;margin:12px 0}
th{background:var(--s2);text-align:left;padding:7px 9px;border-bottom:2px solid var(--line2);
color:var(--ink2);font-weight:600;white-space:nowrap}
td{padding:6px 9px;border-bottom:1px solid var(--line);vertical-align:top}
tr:hover td{background:var(--acc-s)}
td.num,th.num{text-align:right;font-family:'IBM Plex Mono',monospace}
tr.hot td{background:var(--hi-b)}
.tw{overflow-x:auto}
.callout{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--acc);
border-radius:0 10px 10px 0;padding:15px 18px;margin:20px 0}
.callout.hot{border-left-color:var(--hi)}
.callout h3{margin:0 0 8px}
.fix{background:var(--surface);border:1px solid var(--line);border-radius:10px;
padding:14px 16px;margin:10px 0}
.fix .hd{display:flex;gap:9px;align-items:baseline;flex-wrap:wrap}
.badge{font-size:10.5px;font-weight:700;border-radius:5px;padding:2px 8px}
.b-중대{background:var(--hi-b);color:var(--hi)} .b-보완{background:var(--med-b);color:var(--med)}
.b-개선{background:var(--low-b);color:var(--low)} .b-참고{background:var(--na-b);color:var(--na)}
.fix .t{font-size:15px;font-weight:600}
.fix .c{font-family:'IBM Plex Mono',monospace;font-size:12px;color:var(--ink3)}
.fix .why{font-size:13.5px;color:var(--ink2);margin:8px 0}
.fix ul{margin:6px 0;padding-left:18px}
.fix li{font-size:13.5px;color:var(--ink);margin-bottom:3px}
.cite{background:var(--s2);border-radius:8px;padding:10px 12px;margin-top:9px;font-size:12.5px}
.cite b{color:var(--acc)}
.cite blockquote{margin:5px 0;padding-left:10px;border-left:2px solid var(--line2);
color:var(--ink3);font-size:12px;font-style:italic}
footer{margin-top:44px;padding:22px 0 56px;border-top:1px solid var(--line);
font-size:12.5px;color:var(--ink3);line-height:1.8}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
"""


def bar(label, n, mx, hot=False, unit=""):
    return (f'<div class="brow"><span class="lab">{label}</span>'
            f'<span class="tr"><i class="fl{" hot" if hot else ""}" '
            f'style="width:{n / mx * 100 if mx else 0:.1f}%"></i></span>'
            f'<span class="v">{n:,}{unit}</span></div>')


def main() -> None:
    pf_path, au_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
    # 네 번째 인자로 audit_full 의 --summary 를 주면 문서집합 지적도 싣는다
    summary = sys.argv[4] if len(sys.argv) > 4 else None
    pf = json.load(open(pf_path, encoding="utf-8"))
    # 전량 감사는 JSONL 이므로 공용 로더를 쓴다 (JSON 단일도 그대로 받는다)
    au = load_audit(au_path, summary)
    rows, docs = pf["rows"], au["documents"]

    yr = Counter(r["year"] for r in rows)
    pl = Counter(r["plant"] for r in rows if r["plant"])
    eqc = Counter(r["equip_name"] for r in rows if r["equip_name"])
    dmg = Counter(d for r in rows for d in r["damage"])

    # 지적 밀도
    dens = defaultdict(lambda: {"n": 0, "hi": 0, "med": 0, "codes": Counter()})
    dens_eq = defaultdict(lambda: {"n": 0, "hi": 0, "med": 0, "codes": Counter()})
    for d in docs:
        for k, b in ((d.get("plant") or "?", dens),
                     (d.get("equip_name") or "?", dens_eq)):
            x = b[k]
            x["n"] += 1
            for f in d["findings"]:
                x["codes"][f["code"]] += 1
                if f["severity"] == "HIGH":
                    x["hi"] += 1
                elif f["severity"] == "MED":
                    x["med"] += 1

    def dens_rows(b, lm):
        out = []
        items = [(k, v) for k, v in b.items() if k != "?" and v["n"] >= 3]
        items.sort(key=lambda kv: -(kv[1]["hi"] + kv[1]["med"]) / kv[1]["n"])
        for k, v in items:
            r = (v["hi"] + v["med"]) / v["n"]
            top = v["codes"].most_common(1)
            tn = FIX.get(top[0][0], {}).get("what", top[0][0])[:38] if top else "—"
            out.append(f'<tr class="{"hot" if r >= 2 else ""}">'
                       f'<td>{lm.get(k, k)}</td><td class="num">{v["n"]}</td>'
                       f'<td class="num">{v["hi"]}</td><td class="num">{v["med"]}</td>'
                       f'<td class="num">{r:.1f}</td><td>{tn}</td></tr>')
        return "".join(out)

    # 지적 코드 집계
    codes = Counter(f["code"] for d in docs for f in d["findings"])
    order = {"중대": 0, "보완": 1, "개선": 2, "참고": 3}
    fixes = sorted(((c, n) for c, n in codes.items() if c in FIX),
                   key=lambda x: (order.get(FIX[x[0]]["grade"], 9), -x[1]))

    fix_html = []
    for c, n in fixes:
        fx = FIX[c]
        cites = ""
        for k in fx["cites"]:
            cc = CIT.CITES[k]
            q = (f'<blockquote>{cc["quote"][:300]}</blockquote>'
                 if cc.get("quote") else "")
            # note 는 선택 항목이다. source(확인 경로)가 있으면 함께 보인다 —
            # "이 조항을 어디서 확인했는가"가 보고서의 신뢰 근거다.
            meta = " · ".join(x for x in (cc.get("note"), cc.get("source")) if x)
            cites += (f'<div class="cite"><b>{cc["doc"]} {cc["clause"]}</b>'
                      f'{q}' + (f'<div>{meta}</div>' if meta else "") + '</div>')
        fix_html.append(
            f'<div class="fix"><div class="hd">'
            f'<span class="badge b-{fx["grade"]}">{fx["grade"]}</span>'
            f'<span class="t">{fx["what"]}</span>'
            f'<span class="c">{n}건</span></div>'
            f'<div class="why">{fx["why"]}</div>'
            f'<ul>' + "".join(f"<li>{h}</li>" for h in fx["how"]) + "</ul>"
            + cites + "</div>")

    ymax = max(yr.values())
    pmax = max(pl.values())
    emax = max(eqc.values())
    dmax = max(dmg.values())

    n_clean = au["n_clean"]
    html = f"""<title>NCR 아카이브 진단</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>{CSS}</style>
<div class="wrap">
  <header class="top">
    <div class="eyebrow">mydrive_NCR / originals · 2012–2026</div>
    <h1>NCR 아카이브 진단</h1>
    <p class="lede">설비검사팀 NCR 아카이브 전체를 공장·설비별로 훑고, 문서를 열어
      작성 품질을 점검한 결과. 지적마다 코드·사내스펙 근거를 붙였다.</p>
    <div class="kpis">
      <div class="kpi"><div class="v">{pf['n_ncr']:,}</div>
        <div class="l">NCR 문서 (전체 {pf['n_files']:,}개 파일)</div></div>
      <div class="kpi"><div class="v">{len(pl)}</div><div class="l">공장</div></div>
      <div class="kpi"><div class="v">{len(eqc)}</div><div class="l">설비 분류</div></div>
      <div class="kpi"><div class="v">{au['n_docs']}</div>
        <div class="l">본문 점검 문서 (표본)</div></div>
      <div class="kpi"><div class="v">{n_clean}</div>
        <div class="l">지적 없음 ({n_clean / au['n_docs'] * 100:.0f}%)</div></div>
    </div>
  </header>

  <h2><span class="n">01</span>연도별 발행</h2>
  <div class="bars">{''.join(bar(y, yr[y], ymax) for y in sorted(yr))}</div>

  <h2><span class="n">02</span>공장별</h2>
  <div class="bars">{''.join(bar(PLANT.get(k, k), n, pmax) for k, n in pl.most_common(16))}</div>

  <h2><span class="n">03</span>설비별</h2>
  <div class="bars">{''.join(bar(k, n, emax) for k, n in eqc.most_common(14))}</div>

  <h2><span class="n">04</span>손상유형 (제목 기준)</h2>
  <div class="bars">{''.join(bar(k, n, dmax) for k, n in dmg.most_common(14))}</div>

  <h2><span class="n">05</span>작성 품질 — 공장·설비별 지적 밀도</h2>
  <p>본문을 연 <b>{au['n_docs']}건</b>을 기준으로 문서당 지적 수를 계산했다.
    표본 수가 다르므로 절대 건수보다 <b>문서당 지적</b>을 봐야 한다.
    2.0 이상은 붉게 표시했다.</p>
  <div class="tw"><table>
    <thead><tr><th>공장</th><th class="num">문서</th><th class="num">중대</th>
      <th class="num">보완</th><th class="num">문서당</th><th>가장 많은 지적</th></tr></thead>
    <tbody>{dens_rows(dens, PLANT)}</tbody></table></div>
  <div class="tw"><table>
    <thead><tr><th>설비</th><th class="num">문서</th><th class="num">중대</th>
      <th class="num">보완</th><th class="num">문서당</th><th>가장 많은 지적</th></tr></thead>
    <tbody>{dens_rows(dens_eq, {})}</tbody></table></div>

  <div class="callout hot">
    <h3>문서 품질이 설비군에 따라 크게 갈린다</h3>
    <p style="margin:0;font-size:13.5px">가열로·NCC 계열 NCR은 Design Data와 항목별
      원인·대책이 대체로 갖춰져 있다(문서당 지적 0.1~0.3). 반면 <b>유틸리티(1·2단지 동력),
      저장탱크, 부속설비(덕트·소음기·공랭식)</b> NCR은 Design Data가 2~3항목으로 축약되어
      문서당 지적이 3배 이상이다. 같은 양식을 쓰는데 설비군에 따라 채우는 항목이
      달라진 것으로, 양식 자체보다 <b>작성 관행</b>의 차이로 보인다.</p>
  </div>

  <h2><span class="n">06</span>지적사항과 수정안</h2>
  <p>지적마다 <b>무엇이 문제인지 · 왜 문제인지 · 어떻게 고칠지 · 근거</b>를 정리했다.
    인용 조항은 모두 사내 <code>01 기술자료</code>의 실제 문서에서 확인한 것이다.</p>
  {''.join(fix_html)}

  <footer>
    아카이브 전체는 <b>파일명 기준</b>으로 공장·설비·손상유형을 분류했고
    (설비 태그 <code>&lt;공장&gt;&lt;단지&gt;-&lt;설비코드&gt;&lt;번호&gt;</code> 및 공장명),
    작성 품질은 <b>문서를 열어</b> 점검했다 — 27TA 검토분 전량과 공장×설비 계층 표본.
    문서 계열(단일형·다건형·PM보고서)마다 필수 항목이 달라 기준을 나눠 적용했다.<br>
    이 진단은 양식 완결성과 서술 구조를 본 것이고, 손상기구 판정이 기술적으로 옳은지는
    별도 대조가 필요하다.
  </footer>
</div>
"""
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"생성: {out} ({os.path.getsize(out)/1024:.0f} KB)")


if __name__ == "__main__":
    main()
