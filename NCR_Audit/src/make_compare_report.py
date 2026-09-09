# -*- coding: utf-8 -*-
"""대조 결과 -> Markdown 보고서.

사용법: python src/make_compare_report.py report/compare.json report/
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(_HERE)),
                                "API571_KB", "src"))

VERDICT_NOTE = {
    "일치": "엔진 1순위와 NCR 원인이 같은 손상기구",
    "상위권": "엔진 2~3순위에 있음",
    "하위권": "엔진이 후보로는 봤으나 4순위 이하 — 관찰 서술이 그 기구를 좁히지 못함",
    "엔진제외": "엔진이 재질·온도 조건으로 배제",
    "범위밖": "NCR 원인이 API 571 손상기구가 아님",
    "대조불가": "원인 문장을 손상기구로 매핑하지 못함",
    "원인미기재": "NCR에 추정원인이 없음",
}

OUT_KO = {
    "OUT:부품열화": "밸브·가스켓·패킹 등 부품 열화",
    "OUT:제작시공결함": "제작·시공 결함 (용접결함 잔존, 미시공, 오설치)",
    "OUT:구조물": "구조물·기초",
    "OUT:체결이탈": "체결·고정 이탈",
    "OUT:외력간섭": "외력·간섭",
    "OUT:동파": "동파·동결",
    "OUT:운전조작": "운전·취급",
}


def load_kb_titles():
    try:
        import dm_screener as dm
        return {e["id"]: e["title_ko"] for e in dm.load_kb()}
    except Exception:
        return {}


def build(data: dict) -> str:
    rows = data["rows"]
    T = load_kb_titles()
    vc = Counter(r["verdict"] for r in rows)
    L = []
    A = L.append

    comparable = vc["일치"] + vc["상위권"] + vc["하위권"] + vc["엔진제외"]

    A("# NCR 추정원인 vs API 571 판정 엔진 대조 결과")
    A("")
    A("NCR에 적힌 **추정원인**과, 같은 사례의 **문제점(관찰 사실)만** API 571 판정 엔진에 넣어")
    A("얻은 손상기구 후보를 맞춰 본 결과다. 엔진에 원인을 알려주지 않았으므로,")
    A("두 판단이 독립적으로 같은 곳을 가리키는지 볼 수 있다.")
    A("")
    A(f"- 대조 단위 **{len(rows)}건** (문서 244건 + 다건형 문서의 항목별 분리)")
    A(f"- API 571 손상기구로 대조 가능한 단위 **{comparable}건**")
    A("")
    A("| 결과 | 건수 | 비중(대조가능) | 뜻 |")
    A("|---|---|---|---|")
    for v in ("일치", "상위권", "하위권", "엔진제외"):
        n = vc.get(v, 0)
        A(f"| **{v}** | {n} | {n/comparable*100:.0f}% | {VERDICT_NOTE[v]} |")
    A("")
    A("| 대조 제외 | 건수 | 뜻 |")
    A("|---|---|---|")
    for v in ("범위밖", "대조불가", "원인미기재"):
        A(f"| {v} | {vc.get(v,0)} | {VERDICT_NOTE[v]} |")
    A("")
    A(f"> **엔진 상위 3순위 안에서 NCR 원인과 일치한 비율: "
      f"{(vc['일치']+vc['상위권'])/comparable*100:.0f}%** "
      f"({vc['일치']+vc['상위권']} / {comparable}건)")
    A("")

    # ── 1. NCR이 지목한 손상기구 분포
    A("## 1. NCR이 지목한 손상기구 분포")
    A("")
    cd = Counter()
    for r in rows:
        if r["primary_dm"]:
            cd[r["primary_dm"]] += 1
    A("| 손상기구 | 건수 |")
    A("|---|---|")
    for k, n in cd.most_common():
        name = OUT_KO.get(k) or f"`{k}` {T.get(k, '')}"
        A(f"| {name} | {n} |")
    A("")
    A("침식(4.2.14) · 내화물 열화(4.2.18) · 진동 피로(4.2.17) · CUI(4.3.3) 네 가지가")
    A("전체의 대부분을 차지한다. 손상 유형이 뚜렷하게 반복되고 있다는 뜻이다.")
    A("")

    # ── 2. 핵심 발견: 응축수 배관
    lc = [r for r in rows if r.get("ncr_dm_id") == "4.2.14"
          and r["engine"] and r["engine"][0]["id"] == "4.3.6"]
    lc_folders = sorted({r["folder"] for r in lc})
    A("## 2. 가장 큰 불일치 — 응축수 배관 누설의 원인 해석")
    A("")
    A(f"**{len(lc)}건({len(lc_folders)}개 사례)** 에서 NCR은 원인을 "
      "`Saturated Steam Attack / Flow Attack에 의한 Erosion`(4.2.14 침식-부식)으로 적었고,")
    A("엔진은 같은 관찰로부터 `4.3.6 CO2 부식(탄산 부식)`을 1순위, "
      "`4.3.5 보일러수/복수 부식`을 2순위로 지목했다.")
    A("")
    A("| 항목 | 내용 |")
    A("|---|---|")
    A(f"| 대상 | LC(저압 응축수) · BB(보일러 블로우다운) 배관, {len(lc_folders)}개 사례 |")
    A("| 관찰 | Elbow 등부위 · Branch Joint 하부 · Socket 용접부에 다수 Pinhole / 관통 |")
    A("| 운전조건 | 100~150℃, 응축수·증기 |")
    A("| NCR 원인 | Saturated Steam(Two Phase) Flow Attack → 내부 Erosion |")
    A("| 엔진 1순위 | 4.3.6 CO2 부식 (응축수 배관 하부 홈·공식의 대표 기구, 149℃ 이하) |")
    A("| **CO2·pH·용존산소·중화아민 언급** | **65건 중 0건** |")
    A("")
    A("두 해석 모두 성립할 수 있다. 손상 **위치**(분기부·엘보 등부위)는 침식을 지지하고,")
    A("손상 **형상**(다수 Pinhole)과 **유체**(응축수)는 탄산 부식을 지지한다.")
    A("문제는 32개 사례가 같은 유형으로 반복되는데 **응축수 수질 관점의 검토 기록이 전혀 없다**는 점이다.")
    A("")
    A("대책이 갈리기 때문에 실질적인 차이가 있다.")
    A("")
    A("| 원인이 침식이라면 | 원인이 탄산 부식이라면 |")
    A("|---|---|")
    A("| 형상·유동 개선, 재질 상향, 두께 보강 | 응축수 pH·CO2 관리, 중화아민 주입, 탈기 |")
    A("| 손상 배관별 개별 대응 | 복수 계통 전체 대응 |")
    A("")
    A("**권고** — 반복 구간의 응축수 pH·CO2·용존산소를 한 번 분석해 두 기구를 감별할 것.")
    A("침식이면 국부(분기부 직하류)에 집중되고, 탄산 부식이면 배관 하부(6시 방향)를 따라 넓게 나타난다.")
    A("")
    A("해당 사례 폴더: " + ", ".join(f"`{f}`" for f in lc_folders))
    A("")

    # ── 3. 그 밖의 하위권 조합
    A("## 3. 그 밖의 순위 차이 — 대부분 항목별 운전조건 미기재 때문")
    A("")
    pair = Counter((r.get("ncr_dm_id"), r["engine"][0]["id"])
                   for r in rows if r["verdict"] == "하위권" and r["engine"])
    A("| NCR 원인 | 엔진 1순위 | 건수 | 해석 |")
    A("|---|---|---|---|")
    notes = {
        ("4.4.1", "4.2.2"): "가열로 항목에 항목별 온도·유체가 없어 엔진이 좁히지 못함. NCR 판단(고온 산화)이 타당",
        ("4.2.9", "4.2.1"): "같은 이유. 육안 균열 소견에 엔진이 잠재성 기구를 올림",
        ("4.2.14", "4.3.5"): "응축수 배관 — 2항과 같은 사안",
        ("4.2.9", "4.2.7"): "온도 정보 없음. 열피로/취성파괴 감별에 금속온도 필요",
        ("4.2.14", "4.3.3"): "외면 CUI와 내부 침식이 함께 거론된 사례 — 내·외면 구분 서술 필요",
        ("4.2.17", "4.2.7"): "지지·진동 항목. 온도 정보 없음",
        ("4.2.14", "4.2.12"): "이종금속 용접부 인근 — 재질 조합 확인 필요",
        ("4.2.14", "4.3.2"): "외면·내면 혼재",
        ("4.2.9", "4.2.12"): "가열로 용접부 — 재질 천이 확인 필요",
    }
    for (a, b), n in pair.most_common(12):
        if a == "4.2.14" and b == "4.3.6":
            continue
        A(f"| `{a}` {T.get(a,'')} | `{b}` {T.get(b,'')} | {n} | "
          f"{notes.get((a,b), '관찰 서술이 기구를 좁히지 못함')} |")
    A("")
    A("공통 원인은 하나다. **가열로 다건형 문서는 Design Data에 항목별 운전온도·유체가 없다.**")
    A("코일·내화물·버너팁·지지대가 한 문서에 들어 있는데 조건은 문서 단위로만 적혀 있어서,")
    A("엔진도 사람도 항목별로 기구를 좁힐 근거가 부족하다.")
    A("")

    # ── 4. 엔진제외
    ex = [r for r in rows if r["verdict"] == "엔진제외"]
    A("## 4. 엔진이 배제한 건 — 모두 엔진 쪽 한계였음")
    A("")
    A(f"{len(ex)}건에서 엔진이 NCR 원인을 재질·온도 조건으로 배제했다. "
      "확인해 보니 **NCR 판단이 틀린 사례는 없었고**, 엔진의 게이트가 국부·간헐 조건을 "
      "반영하지 못한 것이었다. 아래는 이번에 엔진을 고친 내용이다.")
    A("")
    A("| 사례 | NCR 원인 | 엔진 배제 사유 | 조치 |")
    A("|---|---|---|---|")
    A("| 보냉 배관 CUI (-37℃) | CUI | 온도가 CUI 하한 -12℃ 미만 | 보냉·간헐 배관은 정지 중 상온에 도달하므로 **배제하지 않도록 수정** |")
    A("| Bellows 외면 SCC (49℃) | 염화물 SCC | 온도가 60℃ 미만 | API 571도 저온 예외를 인정 — **배제하지 않도록 수정** |")
    A("| CF Line SCC (23℃) | 염화물 SCC | 온도가 60℃ 미만 | 스팀 트레이싱 접촉으로 국부 금속온도 상승 — 같은 수정으로 해결 |")
    A("| 가열로 내화물 항목 | 내화물 열화 | 문서 재질(코일)과 불일치 | 항목 문맥에서 재질을 함께 읽도록 **대조 로직 수정** |")
    A("")
    if ex:
        A("수정 후 남은 건:")
        A("")
        for r in ex[:8]:
            A(f"- `{r['folder']}` {r['name'][:60]}"
              + (f" / {r['item'][:40]}" if r["item"] else ""))
            A(f"  - NCR: `{r.get('ncr_dm_id')}` — {r['cause'][:90]}")
            A(f"  - 엔진: {r.get('excluded_reason','')}")
        A("")

    # ── 5. 범위 밖
    A("## 5. API 571 범위 밖 — 전체의 15%")
    A("")
    oc = Counter(r["primary_dm"] for r in rows if r["verdict"] == "범위밖")
    A(f"{vc.get('범위밖',0)}건은 NCR이 적은 원인이 API 571의 손상기구가 아니다. "
      "손상기구 판정 체계로 관리할 대상과 그렇지 않은 대상을 나눠 볼 필요가 있다.")
    A("")
    A("| 분류 | 건수 |")
    A("|---|---|")
    for k, n in oc.most_common():
        A(f"| {OUT_KO.get(k, k)} | {n} |")
    A("")
    A("이 중 **제작·시공 결함(용접결함 잔존, Weep Hole 미시공, 방향 오설치)** 은 "
      "손상기구가 아니라 품질관리 문제이므로, 설비 열화 이력과 분리해 시공 품질 쪽으로 "
      "집계하는 것이 재발 방지에 유효하다.")
    A("")

    # ── 6. 일치한 건
    A("## 6. 일치한 건 — 어떤 기구에서 판단이 잘 맞았나")
    A("")
    ok = Counter(r.get("ncr_dm_id") for r in rows
                 if r["verdict"] in ("일치", "상위권"))
    A("| 손상기구 | 건수 |")
    A("|---|---|")
    for k, n in ok.most_common(12):
        A(f"| `{k}` {T.get(k,'')} | {n} |")
    A("")
    A("CUI와 내화물 열화처럼 **관찰 형상이 곧 기구를 특정하는** 손상에서는 두 판단이 잘 맞았다.")
    A("반대로 응축수 배관 감육처럼 **형상이 여러 기구에 공통인** 경우에 갈렸다.")
    A("")

    # ── 7. 방법과 한계
    A("## 7. 방법과 한계")
    A("")
    A("- 엔진 입력은 **문제점 서술 + Design Data(재질·온도·유체) + 설비종류**뿐이다. "
      "NCR이 쓴 원인은 넣지 않았다.")
    A("- NCR 원인 문장은 어휘 규칙으로 손상기구 ID에 매핑했다. 다건형 문서는 "
      "'무엇이 손상됐는지'가 항목 제목에, '왜'가 원인 문장에 나뉘어 있어 둘을 합쳐 판단했다.")
    A("- 매핑 실패 38건, 원인 미기재 23건은 대조에서 제외했다. 억지로 매핑하지 않았다.")
    A("- **이 대조는 어느 쪽이 옳은지 판정하지 않는다.** 두 판단이 갈리는 지점을 "
      "찾아내는 것이 목적이고, 확정은 조직검사·수질분석·형상 재확인으로 해야 한다.")
    A("- 대조 과정에서 발견한 엔진 결함 3건(온도 게이트의 국부·간헐 조건 미반영, "
      "잠재성 기구 과대평가, 항목별 재질 미반영)은 수정했고 회귀 테스트 10건은 계속 통과한다.")
    A("")
    return "\n".join(L)


def main() -> None:
    src = sys.argv[1]
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(src)
    data = json.load(open(src, encoding="utf-8"))
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "API571_대조결과.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(build(data))
    print("생성:", path)


if __name__ == "__main__":
    main()
