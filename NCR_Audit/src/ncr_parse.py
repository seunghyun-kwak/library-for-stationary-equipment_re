# -*- coding: utf-8 -*-
"""NCR(보수작업 요청서) 문서 파서.

Word COM으로 추출한 문단 목록을 표준 양식 구조로 분해한다.

실제 문서는 양식 변형이 여러 개 있으므로 **번호나 정확한 표기에 의존하지 않고
라벨 패턴으로** 인식한다. 확인된 변형:

  헤더 (4행형 / 5행형 혼용)
    1. Plant/Unit
    2. Line No. | Item No.(Name) | Tag No. | Item No.
    3. Tag Name | Item Name          (5행형만)
    3~4. Inspection Date
    4~5. Inspector
    TITLE

  절 제목
    [개요] [Design Data] [설비이력] [문제점]
    [추정원인] | [원인] | [손상원인]
    [대책] | [보수대책] | [후속대책]
    [임시조치] | [임시조치결과] | [부분조치결과] | [조치결과]

  Design Data 항목
    법규   : 적용법규 | 해당법규 | 인허가
    번호   : Line No. | Item No.(Name) | Tag No.(Name)
    운전조건: 운전조건 [온도/압력/Fluid] | 운전 온도/압력 (Tube/Shell) | Fluid
    재질   : 재질 Spec. | 재질 | 배관 Data | Valve Spec. | 본체 재질 및 사양
    격리   : 격리가능 여부
"""

from __future__ import annotations

import re

# ── 절(section) 인식 ──────────────────────────────────────────────────
SECTION_PAT = re.compile(r"^\[\s*([^\]]{1,60}?)\s*\]")

# 다건형 문서 일부는 절을 대괄호로 따지 않고 본문에 인라인으로 쓴다.
#   □ 현상: ... / □ 추정원인: ... / □ 대책: ...
INLINE_LABEL = re.compile(
    r"^[□■○●]\s*(현상|문제점|검사\s*결과|점검\s*결과|"
    r"(?:추정|손상|발생)?\s*원인|"
    r"(?:보수|후속|개선)?\s*대책|조치\s*(?:결과|사항))\s*[:：]?\s*(.*)$")

# 순서 중요: 임시/부분 조치를 조치결과보다 먼저, 대책을 조치결과보다 먼저 본다
SECTION_RULES = [
    (re.compile(r"^(개요|목적)$"), "개요"),
    (re.compile(r"^(design\s*data|설계\s*data|설계\s*자료|설계조건|"
                r"(line|item|equip\.?|equipment|valve)\s*data|"
                r"(배관|설비|밸브)\s*data)$", re.I), "Design Data"),
    (re.compile(r"^(설비\s*이력|검사\s*이력|정비\s*이력|이력|history)$", re.I), "설비이력"),
    # 아카이브형: "주요 검사 History", "운전 History"
    (re.compile(r"^(주요\s*)?(검사|정비|운전|설비)?\s*history$", re.I), "설비이력"),
    (re.compile(r"^(점검|검사)\s*결과\s*요약$"), "문제점요약"),
    (re.compile(r"^상세\s*(점검|검사)\s*결과"), "문제점"),
    (re.compile(r"^(문제점|현상|점검\s*결과|검사\s*결과)$"), "문제점"),
    (re.compile(r"^((추정|손상|고장|부식|발생)\s*)?원인$"), "추정원인"),
    (re.compile(r"^임시\s*조치(결과|사항|내용)?$"), "임시조치결과"),
    (re.compile(r"^부분\s*조치(결과|사항|내용)?$"), "부분조치결과"),
    (re.compile(r"^((보수|후속|개선|재발\s*방지|조치)\s*)?대책$"), "대책"),
    # 아카이브형: 임시대책 / 단기대책 / 장기대책 / 근본대책
    (re.compile(r"^(임시|단기|중기|장기|영구|근본|항구)\s*대책$"), "대책"),
    # '조치방안'은 계획(대책). '조치사항'·'조치내역'은 실행 결과(조치결과)로 통일 —
    # 2026-10-28 사용자 결정: 조치사항도 무조건 보수현황(조치결과). _resolve_action 이 접는다.
    (re.compile(r"^조치\s*방안$"), "대책"),
    (re.compile(r"^조치\s*(사항|내역)$"), "조치사항"),
    (re.compile(r"^조치\s*(결과|내용|완료)$"), "조치결과"),
    # 첨부·참고 계열. 본문이 아니라 부록이므로 별도 절로 받아야 한다.
    # 인식하지 않으면 직전 절(주로 [조치결과])로 흘러들어 오탐을 만든다.
    (re.compile(r"^(첨부|첨부\s*자료|별첨|부록|참고|참고\s*자료|비고|"
                r"attach(?:ment)?s?|appendix|reference)\s*\d*$", re.I), "첨부"),
]

REQUIRED_SECTIONS = ["개요", "Design Data", "문제점", "추정원인", "대책"]


def match_header(line: str, header: dict) -> bool:
    """헤더 한 줄을 인식해 header 에 담는다. 인식했으면 True.

    parse() 와 parse_archive() 두 곳에서 같은 규칙을 써야 하므로 함수로 둔다.
    'ITEN NO.' 처럼 라벨이 오타인 경우 값은 no 에 담고 오타 사실을 따로 남긴다
    (전수 조사에서 63건). '없다'와 '오타로 적혔다'는 다른 지적이다."""
    for key, pat in HEADER_RULES:
        m = pat.match(line)
        if not m:
            continue
        if key == "no_typo":
            header.setdefault("no", m.group(1).strip())
            header["no_label_typo"] = line.split(":")[0].strip()
        else:
            header.setdefault(key, m.group(1).strip())
        return True
    return False


def canon_section(label: str) -> str | None:
    s = re.sub(r"\s+", " ", label).strip()
    for pat, key in SECTION_RULES:
        if pat.match(s) or pat.match(s.replace(" ", "")):
            return key
    # [Radiant Coil 보수대책], [U1-DA2201G Design Data] 처럼 앞에 설비명·설명이
    # 붙은 절 제목
    if len(s) <= 40:
        if re.search(r"(보수|후속|개선)?\s*대책$", s):
            return "대책"
        if re.search(r"(추정|손상|발생)?\s*원인$", s):
            return "추정원인"
        if re.search(r"조치\s*결과$", s):
            return "조치결과"
        if re.search(r"(design\s*data|설계\s*data)$", s, re.I):
            return "Design Data"
        if re.search(r"(설비\s*이력|검사\s*이력|history)$", s, re.I):
            return "설비이력"
        if re.match(r"^(첨부|별첨|부록|참고|비고|attach|appendix)", s, re.I):
            return "첨부"
    return None


# Design Data 항목이 독립 절로 올라온 변형: [관련법규], [격리여부], [운전조건]
DD_AS_SECTION = re.compile(
    r"^(적용|관련|해당)?\s*법규$|^인허가$|"
    r"^격리\s*(가능\s*)?(여부)?$|"
    r"^운전\s*조건$|^설계\s*조건$|^재질(\s*spec\.?)?$", re.I)


def _split_inline(lines: list[str], default_key: str) -> dict[str, list[str]]:
    """'□ 추정원인: ...' 처럼 본문에 인라인으로 쓴 절을 분리한다."""
    out: dict[str, list[str]] = {}
    cur = default_key
    for ln in lines:
        m = INLINE_LABEL.match(ln.strip())
        if m:
            lab = re.sub(r"\s+", "", m.group(1))
            if lab.endswith("원인"):
                cur = "추정원인"
            elif lab.endswith("대책"):
                cur = "대책"
            elif lab.startswith("조치"):
                cur = "조치결과"
            else:
                cur = "문제점"
            rest = m.group(2).strip()
            out.setdefault(cur, [])
            if rest:
                out[cur].append(rest)
            continue
        out.setdefault(cur, []).append(ln)
    return out


# ── 헤더 필드 (번호 무시, 라벨로 인식) ────────────────────────────────
# 번호 표기가 지저분하다: "4." "4.." "4)" "4 ." 모두 나온다
NUM = r"^\s*\d{0,2}\s*[.．)]*\s*"
# 기기·라인 식별자 라벨의 앞부분. 슬래시 병기형("ITEM / LINE")까지 받는다
NO_HEAD = (r"(?:Line|Item|Tag|Equip\.?|Equipment|Valve|Pump)"
           r"(?:\s*/\s*(?:Line|Item|Tag|Equip\.?|Equipment))?")
HEADER_RULES = [
    # PLANT/UNIT · PLANT · UNIT · PLANT(UNIT) 모두 쓰인다
    ("plant", re.compile(NUM + r"(?:Plant|Unit)(?:\s*[/(]\s*Unit\s*\)?)?"
                               r"\s*[:：]\s*(.*)$", re.I)),
    ("date", re.compile(NUM + r"Inspection\s*Date\s*[:：]\s*(.*)$", re.I)),
    ("inspector", re.compile(NUM + r"Inspector\s*[:：]\s*(.*)$", re.I)),
    # No. 계열 — Name 전용 행보다 먼저 잡히도록 No. 를 요구.
    # 라벨 변형이 많다: "ITEM / LINE NO.", "EQUIPMENT NO.", "PUMP NO.",
    # "LINE NO.(NAME)", "LINENO.", "VALVE NO. / LINE NO."
    ("no", re.compile(NUM + NO_HEAD + r"\s*No\.?\s*"
                            r"(?:[.(]?\s*Name\s*\)?)?\s*[:：]\s*(.*)$", re.I)),
    # 같은 뜻인데 오타로 적힌 경우 — 'ITEN NO.' 가 63건. 값은 살리고 오타로 표시한다
    ("no_typo", re.compile(NUM + r"(?:Iten|Itme|Lin|Tag\s*N0)\s*(?:No|N0)\.?"
                                 r"\s*[:：]\s*(.*)$", re.I)),
    ("name", re.compile(NUM + NO_HEAD + r"\s*Name\.?\s*[:：]\s*(.*)$", re.I)),
    # 문서번호 — 기기 식별자가 아니지만 사건 추적에 쓸 수 있어 따로 담는다
    ("ncr_no", re.compile(NUM + r"NCR\s*No\.?\s*[:：]\s*(.*)$", re.I)),
    ("report_no", re.compile(NUM + r"Report\s*No\.?\s*[:：]\s*(.*)$", re.I)),
    ("title", re.compile(r"^\s*TITLE\s*[:：]\s*(.*)$", re.I)),
]

HEADER_REQUIRED = [("plant", "Plant/Unit"), ("no", "Line/Item/Tag No."),
                   ("date", "Inspection Date"), ("inspector", "Inspector"),
                   ("title", "TITLE")]

# ── Design Data 항목 ──────────────────────────────────────────────────
DD_RULES = [
    ("법규", re.compile(r"(적용\s*법규|해당\s*법규|인허가|관련\s*법규)")),
    ("번호", re.compile(r"(Line|Item|Tag|Equip\.?)\s*No\.?", re.I)),
    # 라벨 표기가 넓다: 운전조건 / 운전온도 / 설계온도 / 유 체 / Fluid / Tube Side …
    ("운전조건", re.compile(r"(운전\s*조건|운전\s*온도|운전\s*압력|"
                        r"설계\s*조건|설계\s*온도|설계\s*압력|"
                        r"사용\s*온도|사용\s*압력|최고\s*온도|"
                        r"Design\s*Cond|Oper\.?\s*Cond|Fluid|Service|"
                        r"Tube\s*Side|Shell\s*Side|유\s*체|유체명)", re.I)),
    ("재질", re.compile(r"(재질|재료|Material|배관\s*Data|Pipe\s*Spec|Valve\s*Spec|"
                      r"본체\s*재질|Spec\.?\s*$)", re.I)),
    ("격리", re.compile(r"격리")),
]
DD_REQUIRED = ["법규", "운전조건", "재질", "격리"]

# 캡션 불릿은 문서마다 다르다: □ ■ ○ ● ▪ · ※ ▶ ◐ ◇ ◆ - 등
CAPTION_BULLET = r"[□■○●◇◆▶◐▪▫·※\-]*"
CAPTION_NAME = re.compile(CAPTION_BULLET + r"\s*명\s*칭\s*[:：]?\s*(.*)")
CAPTION_DESC = re.compile(CAPTION_BULLET + r"\s*내\s*용\s*[:：]?\s*(.*)")

BULLET = re.compile(r"^[□■◇◆○●\-·※▶›>]\s*")

# 세 번째 양식: 배관 System PM 점검보고서. 대괄호가 아니라 번호 제목을 쓴다.
#   1. 개 요 / 2. PM System점검결과 요약 / 3. 배관 점검결과 ...
PM_FORM_TITLE = re.compile(r"(Piping\s*PM\s*INSPECTION\s*REPORT|System\s*PM)", re.I)
NUMBERED_SECTION = re.compile(r"^(\d{1,2})\s*[.．)]\s*(.{2,40})$")
PM_HEADER_RULES = [
    ("plant", re.compile(r"^\s*\d*\s*[.．)]*\s*PLANT(?:\s*/\s*UNIT)?\s*[:：]\s*(.*)$", re.I)),
    ("no", re.compile(r"^\s*\d*\s*[.．)]*\s*PM\s*SYSTEM\s*NO\.?\s*[:：]\s*(.*)$", re.I)),
    ("date", re.compile(r"^\s*\d*\s*[.．)]*\s*INSPECTION\s*DATE\s*[:：]\s*(.*)$", re.I)),
    ("inspector", re.compile(r"^\s*\d*\s*[.．)]*\s*INSPECTOR\s*[:：]\s*(.*)$", re.I)),
    ("title", re.compile(r"^\s*TITLE\s*[:：]\s*(.*)$", re.I)),
]

# 다건 NCR(가열로·열교환기 개방검사형): [문제점1] / [문제점-1] 이 항목마다 반복되고
# 그 아래에 항목별 [추정원인] [대책] [조치결과] 가 따라온다.
ITEM_PAT = re.compile(r"^\[\s*문제점\s*[-–—]?\s*(\d{1,2})\s*\]\s*(.*)$")
SUMMARY_PAT = re.compile(r"^\[\s*문제점\s*요약\s*\]")

# 다건 요약표 머리행
SUMMARY_HEAD = re.compile(r"(문제점)")
SUMMARY_ACTION_HEAD = re.compile(r"(대책|조치)")


def doc_type(filename: str) -> str:
    """파일명 앞쪽 대괄호 태그들에서 문서 종류를 읽는다.
    `[NCR-26-CBO-005][임시조치] ...` 처럼 태그가 두 개인 경우도 처리한다."""
    # 아카이브 파일은 "02_[NCR조치완료]..." 처럼 숫자 접두가 붙는다
    fn = re.sub(r"^\d+_", "", filename)
    tags = "".join(re.findall(r"^(?:\[[^\]]*\])+", fn)).replace(" ", "")
    if not tags:                     # "(NCR-D2-01) ..." 처럼 소괄호를 쓴 경우
        m = re.match(r"^\(([^)]*)\)", fn)
        tags = (m.group(1) if m else "").replace(" ", "")
    if "임시조치" in tags:
        return "임시조치"
    if "조치완료" in tags:
        return "조치완료"
    if "부분조치" in tags:
        return "부분조치"
    return "발행"


def _dd_from_lines(lines: list[str]) -> dict[str, list[str]]:
    """'□ 운전조건 온도/압력/Fluid : ...' 형태의 줄에서 항목을 모은다.

    같은 항목이 여러 줄로 나뉜 경우(Tube/Shell 별 온도·압력·유체)를 모두 담고,
    '□ 재질 및 두께' 처럼 라벨만 있고 값이 다음 줄에 오는 형태도 흡수한다."""
    acc: dict[str, list[str]] = {}
    pending = None          # 값이 아직 안 온 항목
    for line in lines:
        body = BULLET.sub("", line).strip()
        if not body:
            continue
        head = re.split(r"[:：]", body, 1)
        label = head[0][:40]
        val = head[1].strip() if len(head) > 1 else ""

        matched = None
        for key, pat in DD_RULES:
            if pat.search(label):
                matched = key
                break

        if matched:
            if val:
                acc.setdefault(matched, []).append(val)
                pending = None
            else:
                # 라벨만 있는 줄 — 다음 줄들을 값으로 받는다
                pending = matched
                acc.setdefault(matched, [])
            continue

        # 라벨이 아닌 줄이고 직전 항목이 값을 기다리는 중이면 값으로 붙인다
        if pending:
            acc[pending].append(body)

    return {k: [v for v in vals if v] for k, vals in acc.items()}


def _dd_from_tables(tables: list[list[list[str]]]) -> dict[str, list[str]]:
    """가열로형 문서의 Design Data 표(라벨|값)에서 항목을 모은다."""
    acc: dict[str, list[str]] = {}
    for tb in tables:
        if not tb or len(tb[0]) < 2:
            continue
        # 라벨 열이 DD 항목으로 보이는 표만 사용
        labels = [(row[0] or "").strip() for row in tb]
        score = sum(1 for lab in labels
                    if any(pat.search(lab) for _, pat in DD_RULES))
        if score < 2:
            continue
        for row in tb:
            lab = (row[0] or "").strip()
            val = " ".join(c.strip() for c in row[1:] if c and c.strip())
            for key, pat in DD_RULES:
                if pat.search(lab):
                    acc.setdefault(key, []).append(val or lab)
                    break
    return acc


def _summary_table(tables: list[list[list[str]]]) -> list[dict] | None:
    """'No. | 구분 | 문제점 | 보수대책' 형태의 다건 요약표를 찾는다."""
    for tb in tables:
        if not tb or len(tb) < 2 or len(tb[0]) < 3:
            continue
        head = [(c or "").strip() for c in tb[0]]
        i_prob = next((i for i, c in enumerate(head) if SUMMARY_HEAD.search(c)), None)
        i_act = next((i for i, c in enumerate(head) if SUMMARY_ACTION_HEAD.search(c)), None)
        if i_prob is None or i_act is None or i_prob == i_act:
            continue
        rows = []
        for row in tb[1:]:
            if not any((c or "").strip() for c in row):
                continue
            rows.append({
                "no": (row[0] or "").strip(),
                "area": (row[1] or "").strip() if len(row) > 1 and i_prob != 1 else "",
                "problem": (row[i_prob] or "").strip() if i_prob < len(row) else "",
                "action": (row[i_act] or "").strip() if i_act < len(row) else "",
            })
        if rows:
            return rows
    return None


def is_pm_form(paragraphs: list[str]) -> bool:
    """배관 System PM 점검보고서인지 판단한다 (NCR 보수작업 요청서와 다른 양식)."""
    head = " ".join((p or "").strip() for p in paragraphs[:6])
    return bool(PM_FORM_TITLE.search(head))


def parse_pm(paragraphs: list[str]) -> dict:
    """PM 점검보고서를 번호 제목 기준으로 분해한다."""
    header: dict[str, str] = {}
    sections: dict[str, list[str]] = {}
    captions: list[tuple[str, str]] = []
    cur = None

    for raw in paragraphs:
        p = (raw or "").strip()
        if not p or p == "/":
            continue

        hit = False
        for key, pat in PM_HEADER_RULES:
            m = pat.match(p)
            if m:
                header.setdefault(key, m.group(1).strip())
                hit = True
                break
        if hit:
            continue

        m = NUMBERED_SECTION.match(p)
        if m:
            label = re.sub(r"\s+", "", m.group(2))
            key = canon_section(label) or label
            cur = key
            sections.setdefault(cur, [])
            continue

        if "명칭" in p[:8] and CAPTION_NAME.search(p):
            captions.append((CAPTION_NAME.search(p).group(1).strip(), ""))
            continue
        if "내용" in p[:8] and CAPTION_DESC.search(p):
            val = CAPTION_DESC.search(p).group(1).strip()
            if captions and captions[-1][1] == "":
                captions[-1] = (captions[-1][0], val)
            else:
                captions.append(("", val))
            continue

        if cur:
            sections[cur].append(p)

    return {
        "header": header, "sections": sections, "section_dates": {},
        "section_order": list(sections), "design_data": {},
        "figure_titles": [], "captions": captions,
        "items": [], "multi": False, "summary_table": None,
        "form": "PM",
    }


# ── 아카이브 「보수작업 요청서」 양식 ─────────────────────────────────
# 절을 대괄호가 아니라 불릿+콜론으로 쓴다:  □ 발생원인(DM) : Caustic SCC ...
ARCHIVE_TITLE = re.compile(r"보수\s*작업\s*요청서")
ARCHIVE_BULLET = re.compile(r"^[□■◆◇○●▶◐▪]\s*(.+)$")
ARCHIVE_ITEM = re.compile(r"^(?:문제점|문제|지적사항)\s*[-–—]?\s*(\d{1,2})$")
PARENS = re.compile(r"\s*[（(][^)）]*[)）]?\s*$")


def is_archive_form(paragraphs: list[str]) -> bool:
    """아카이브 「보수작업 요청서」인지 판단한다."""
    head = " ".join((p or "").strip() for p in paragraphs[:4])
    return bool(ARCHIVE_TITLE.search(head))


def _archive_label(body: str) -> tuple[str, str]:
    """'발생원인(DM) : Caustic ...' → ('발생원인', 'Caustic ...')

    콜론 앞을 절 이름 후보로 보고, 뒤에 붙은 괄호 주석과 번호 기호를 떼어낸다.
    '임시대책(2011 정기보수시 ...)' 처럼 콜론이 없는 경우도 처리한다."""
    parts = re.split(r"[:：]", body, 1)
    head = parts[0]
    tail = parts[1].strip() if len(parts) > 1 else ""
    head = PARENS.sub("", head).strip()
    head = head.rstrip(").］]〕>》 ").strip()
    return head, tail


def parse_archive(paragraphs: list[str],
                  tables: list[list[list[str]]] | None = None) -> dict:
    """불릿 절 + 번호 절을 함께 읽는다."""
    tables = tables or []
    header: dict[str, str] = {}
    sections: dict[str, list[str]] = {}
    order: list[str] = []
    figure_titles: list[str] = []
    captions: list[tuple[str, str]] = []
    items: list[dict] = []

    cur = None
    cur_item = None

    def push(key: str, text: str) -> None:
        if cur_item is not None:
            cur_item["sections"].setdefault(key, []).append(text)
        else:
            sections.setdefault(key, []).append(text)

    def open_section(key: str, item_no: str | None = None,
                     item_title: str = "") -> None:
        nonlocal cur, cur_item
        if item_no is not None:
            cur_item = {"no": item_no, "title": item_title, "sections": {}}
            items.append(cur_item)
            cur = "문제점"
            cur_item["sections"].setdefault("문제점", [])
            return
        cur = key
        if cur_item is None:
            sections.setdefault(key, [])
            if key not in order:
                order.append(key)
        else:
            cur_item["sections"].setdefault(key, [])

    for raw in paragraphs:
        p = (raw or "").strip()
        if not p or p == "/":
            continue

        # 헤더 — 첫 절이 열리기 전에만
        if cur is None and cur_item is None:
            if match_header(p, header):
                continue
        elif re.match(r"^\s*TITLE\s*[:：]", p, re.I):
            # 한 파일에 보고서가 여러 번 덧붙는 경우 — 절 문맥을 끊는다
            header.setdefault("title", re.split(r"[:：]", p, 1)[1].strip())
            cur, cur_item = None, None
            continue

        # 불릿 절
        mb = ARCHIVE_BULLET.match(p)
        if mb:
            head, tail = _archive_label(mb.group(1))
            if head and len(head) <= 24:
                mi = ARCHIVE_ITEM.match(re.sub(r"\s+", "", head))
                if mi:
                    open_section("문제점", mi.group(1), tail)
                    if tail:
                        push("문제점", tail)
                    continue
                key = canon_section(head)
                if key:
                    open_section(key)
                    if tail:
                        push(key, tail)
                    continue
            # 절 이름이 아니면 본문
            if cur or cur_item:
                push(cur or "문제점", mb.group(1).strip())
            continue

        # 번호 절 (1. 개 요 / 3. Design Data)
        mn = NUMBERED_SECTION.match(p)
        if mn:
            head, tail = _archive_label(mn.group(2))
            key = canon_section(head) if head and len(head) <= 24 else None
            if key:
                cur_item = None
                open_section(key)
                if tail:
                    push(key, tail)
                continue

        # 대괄호 — 사진 설명이거나 절 제목
        m = SECTION_PAT.match(p)
        if m:
            label = m.group(1).strip()
            key = canon_section(label)
            if key:
                open_section(key)
                tailtxt = p[m.end():].strip()
                if tailtxt:
                    push(key, tailtxt)
                continue
            figure_titles.append(label)
            continue

        if "명칭" in p[:8] and CAPTION_NAME.match(p):
            captions.append((CAPTION_NAME.match(p).group(1).strip(), ""))
            continue
        if "내용" in p[:8] and CAPTION_DESC.match(p):
            val = CAPTION_DESC.match(p).group(1).strip()
            if captions and captions[-1][1] == "":
                captions[-1] = (captions[-1][0], val)
            else:
                captions.append(("", val))
            continue

        if cur or cur_item:
            push(cur or "문제점", p)

    _resolve_action(sections, order)
    for it in items:
        _resolve_action(it["sections"], list(it["sections"]))

    acc = _dd_from_lines(sections.get("Design Data", []))
    for key, vals in _dd_from_tables(tables).items():
        acc.setdefault(key, []).extend(vals)
    dd = {k: " | ".join(v for v in vals if v) for k, vals in acc.items()}

    return {
        "header": header, "sections": sections, "section_dates": {},
        "section_order": order, "design_data": dd,
        "figure_titles": figure_titles, "captions": captions,
        "items": items, "multi": bool(items),
        "summary_table": _summary_table(tables),
        "form": "ARCHIVE",
    }


def _resolve_action(sections: dict, order: list) -> None:
    """[조치사항] 은 항상 실행 결과([조치결과]) 로 접는다.

    예전에는 [대책] 이 없으면 조치사항을 대책으로 봤으나(문맥 판단), 2026-10-28 사용자 결정으로
    "조치사항도 무조건 보수현황(조치결과)" 로 통일했다. 대책이 없는 문서는 감사에서 대책 미기재로 잡힌다."""
    if "조치사항" not in sections:
        return
    body = sections.pop("조치사항")
    target = "조치결과"
    sections.setdefault(target, []).extend(body)
    if "조치사항" in order:
        order[order.index("조치사항")] = target


def parse(paragraphs: list[str], tables: list[list[list[str]]] | None = None) -> dict:
    if is_pm_form(paragraphs):
        return parse_pm(paragraphs)
    # 아카이브 양식은 절을 불릿으로 쓴다. 대괄호 절이 실제로 인식되는 문서는
    # 27TA 양식이므로 건드리지 않고, 그렇지 않은 것만 아카이브 파서로 보낸다.
    if is_archive_form(paragraphs):
        bracket_sections = sum(
            1 for p in paragraphs
            if (m := SECTION_PAT.match((p or "").strip())) and canon_section(m.group(1))
        )
        if bracket_sections < 2:
            return parse_archive(paragraphs, tables)

    tables = tables or []
    header: dict[str, str] = {}
    sections: dict[str, list[str]] = {}
    section_dates: dict[str, str] = {}
    order: list[str] = []
    figure_titles: list[str] = []
    captions: list[tuple[str, str]] = []
    items: list[dict] = []

    cur = None          # 현재 절 이름
    cur_item = None     # 다건 모드에서 현재 항목

    def push(key: str, text: str) -> None:
        if cur_item is not None:
            cur_item["sections"].setdefault(key, []).append(text)
        else:
            sections.setdefault(key, []).append(text)

    for raw in paragraphs:
        p = (raw or "").strip()
        if not p or p == "/":
            continue

        # 헤더 — 절이 시작되기 전에만 인식
        if cur is None and cur_item is None:
            if match_header(p, header):
                continue

        # 다건 항목 머리 — [문제점1] 제목
        mi = ITEM_PAT.match(p)
        if mi:
            cur_item = {"no": mi.group(1), "title": mi.group(2).strip(),
                        "sections": {}}
            items.append(cur_item)
            cur = "문제점"
            continue

        # [문제점 요약]
        if SUMMARY_PAT.match(p):
            cur, cur_item = "문제점요약", None
            sections.setdefault(cur, [])
            order.append(cur)
            continue

        # 일반 절 제목
        m = SECTION_PAT.match(p)
        if m:
            label = m.group(1).strip()
            # Design Data 항목이 독립 절로 올라온 경우 — 값을 Design Data 로 모은다
            if DD_AS_SECTION.match(re.sub(r"\s+", " ", label).strip()):
                tail = p[m.end():].lstrip(" :：").strip()
                sections.setdefault("Design Data", []).append(
                    f"{label} : {tail}" if tail else label)
                cur = "Design Data"
                if "Design Data" not in order:
                    order.append("Design Data")
                continue
            key = canon_section(label)
            if key:
                cur = key
                if cur_item is None:
                    sections.setdefault(cur, [])
                    order.append(cur)
                else:
                    cur_item["sections"].setdefault(cur, [])
                tail = p[m.end():].strip()
                if tail:
                    if re.match(r"^[\d.\-~\s()년월일]+$", tail):
                        section_dates[cur] = tail
                    else:
                        push(cur, tail)
                continue
            figure_titles.append(label)
            continue

        # 사진 캡션
        if "명칭" in p[:8] and CAPTION_NAME.match(p):
            captions.append((CAPTION_NAME.match(p).group(1).strip(), ""))
            continue
        if "내용" in p[:8] and CAPTION_DESC.match(p):
            val = CAPTION_DESC.match(p).group(1).strip()
            if captions and captions[-1][1] == "":
                captions[-1] = (captions[-1][0], val)
            else:
                captions.append(("", val))
            continue

        if cur:
            push(cur, p)

    # 다건형 항목 안에서 인라인 절(□ 추정원인: ...)을 분리한다
    for it in items:
        body = it["sections"].get("문제점")
        if not body:
            continue
        split = _split_inline(body, "문제점")
        for k, v in split.items():
            if k == "문제점":
                it["sections"]["문제점"] = v
            elif k not in it["sections"] or not any(
                    s.strip(" □■○●\t") for s in it["sections"][k]):
                it["sections"][k] = v

    _resolve_action(sections, order)
    for it in items:
        _resolve_action(it["sections"], list(it["sections"]))

    # Design Data — 문단형 + 표형을 합친다
    acc = _dd_from_lines(sections.get("Design Data", []))
    for key, vals in _dd_from_tables(tables).items():
        acc.setdefault(key, []).extend(vals)
    dd = {k: " | ".join(v for v in vals if v) for k, vals in acc.items()}

    return {
        "header": header,
        "sections": sections,
        "section_dates": section_dates,
        "section_order": order,
        "design_data": dd,
        "figure_titles": figure_titles,
        "captions": captions,
        "items": items,
        "multi": bool(items),
        "summary_table": _summary_table(tables),
        "form": "NCR",
    }


# ── Design Data 값 해석 ───────────────────────────────────────────────
# ㎏/㎠ 처럼 단위 안에 슬래시가 들어가므로, 항목 구분자로 나누기 전에 보호한다.
# 유체 약어 중 슬래시가 든 것들. 항목 구분자로 쪼개지기 전에 보호한다.
FLUID_PROTECT = [
    (re.compile(r"(?<![A-Za-z])C\s*/\s*W(?![A-Za-z])", re.I), "CW"),
    (re.compile(r"(?<![A-Za-z])([YWRPD])\s*/\s*W(?![A-Za-z])", re.I), r"W"),
    (re.compile(r"(?<![A-Za-z])([HLM])\s*/\s*([SCP])(?![A-Za-z])", re.I), r""),
    (re.compile(r"(?<![A-Za-z])I\s*/\s*A(?![A-Za-z])", re.I), "IA"),
    (re.compile(r"(?<![A-Za-z])P\s*/\s*A(?![A-Za-z])", re.I), "PA"),
]

UNIT_PROTECT = [
    (re.compile(r"(?:㎏|kg)\s*/\s*(?:㎠|cm\s*2?|cm²)", re.I), "kgcm2"),
    (re.compile(r"N\s*/\s*mm\s*2?", re.I), "Nmm2"),
    (re.compile(r"lb\s*/\s*in\s*2?", re.I), "psi"),
]

TEMP_PAT = re.compile(r"(-?\d+(?:\.\d+)?)\s*(?:°\s*C|℃|도씨|deg\s*C)", re.I)
TEMP_LOOSE = re.compile(r"(-?\d+(?:\.\d+)?)\s*(?:°|º)")
PRESS_PAT = re.compile(r"(-?\d+(?:\.\d+)?)\s*(?:㎏㎠|kgcm2|barg?|bar|MPa|psi|kPa|Nmm2)", re.I)
PRESS_WORD = re.compile(r"(?<![A-Za-z])(ATM|Atmospheric|대기압|상압|진공|"
                        r"Vacuum|FV|Full\s*Vacuum)(?![A-Za-z])", re.I)
# 'AMB' / 'Ambient' / '상온' 은 온도를 적은 것이다 (수치가 없어도 서술은 있다)
TEMP_WORD = re.compile(r"(?<![A-Za-z])(AMB|Ambient|상온|대기온도|NORMAL\s*TEMP)"
                       r"(?![A-Za-z])", re.I)
# 사내 문서는 유체를 약어로 적는다 — C/W(냉각수), HS/MS/LS(스팀 등급),
# LC/MC/HC(응축수 등급), YW/WW/RW/PW(각종 용수), IA/PA(계기·공정 공기).
# 약어는 한글이 바로 붙는 경우가 많아 \b 대신 전후 영문자 없음을 확인한다.
_FL_ABBR = (r"C\s*/\s*W|CW|CWS|CWR|HS|MS|LS|VLS|LC|MC|HC|LLC|HP|MP|LP|"
            r"YW|WW|RW|PW|DW|BFW|IA|PA|N2|H2|O2|FG|EG|EO|SM|EB|PX|MX|OX|"
            r"NG|LPG|LNG|H2S|CO2|NH3|DMF|NMP|MEA|DEA|MDEA|TEG|MEG")
FLUID_HINT = re.compile(
    r"(service|fluid|steam|water|condensate|solvent|gas|oil|"
    r"h\.?c|naphtha|hydrogen|amine|caustic|air|"
    r"ethane|ethylene|propane|propylene|butane|butadiene|"
    r"benzene|toluene|xylene|styrene|methanol|ammonia|"
    r"quench|process\s*water|fuel\s*gas|flare|sour|"
    r"증기|스팀|물|용수|응축|복수|용제|가스|유분|공기|질소|수소|"
    r"가성|암모니아|나프타|황산|염산|폐수|원수|순수|탈염수|"
    r"nitrogen"
    r")|(?<![A-Za-z])(?:" + _FL_ABBR + r")(?![A-Za-z])", re.I)


SIDE_MARK = re.compile(r"(TUBE\s*SIDE|SHELL\s*SIDE|\bTUBE\b|\bSHELL\b|"
                       r"관측|동측|튜브\s*측|쉘\s*측)", re.I)


def parse_opcond_sides(text: str) -> list[dict]:
    """운전조건을 **측(side)별로** 나눠 읽는다.

    열교환기 Design Data 는 한 줄에 양쪽을 적는다:
        TUBE | H.C | 3.5kg/㎠ | 650/450℃ | SHELL | BFW/BFW+STEAM | 370/350℃
    한 덩어리로 읽으면 처음 만난 유체·온도만 남아 반대쪽 환경을 통째로 잃는다.
    실제로 그 때문에 TLE 셸측 BFW/STEAM 환경을 못 보고 부식피로를 놓쳤다.

    측 표시가 없으면 전체를 한 측으로 보고 기존과 같은 결과를 낸다."""
    if not text:
        return []
    marks = list(SIDE_MARK.finditer(text))
    if len(marks) < 2:
        oc = parse_opcond(text)
        return [dict(oc, side="")]

    out = []
    for i, m in enumerate(marks):
        start = m.end()
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        seg = text[start:end]
        if not seg.strip(" |/\t"):
            continue
        oc = parse_opcond(seg)
        if oc["fluid"] or oc["temp_c"] is not None or oc["pressure"]:
            out.append(dict(oc, side=m.group(0).upper()))
    return out or [dict(parse_opcond(text), side="")]


def parse_opcond(text: str) -> dict:
    """'73.5 °C / 11.9 ㎏/㎠g / H.C+DMF Service' → 온도·압력·유체로 분해."""
    out = {"temp_c": None, "pressure": None, "fluid": None, "raw": text}
    if not text:
        return out

    safe = text
    for pat, rep in FLUID_PROTECT + UNIT_PROTECT:
        safe = pat.sub(rep, safe)

    # 표에서 뽑은 값은 ' | ' 로 이어 붙으므로 그것도 구분자로 본다
    parts = [p.strip() for p in re.split(r"[/／,|¦]", safe) if p.strip()]
    for p in parts:
        if out["temp_c"] is None and (TEMP_PAT.search(p) or TEMP_LOOSE.search(p)):
            m = TEMP_PAT.search(p) or TEMP_LOOSE.search(p)
            out["temp_c"] = float(m.group(1))
            continue
        if out["pressure"] is None and (PRESS_PAT.search(p) or PRESS_WORD.search(p)):
            out["pressure"] = p
            continue
        if out["fluid"] is None and FLUID_HINT.search(p):
            out["fluid"] = p
            continue

    # 항목 구분이 없는 경우 전체 문장에서 다시 찾는다
    if out["temp_c"] is None:
        m = TEMP_PAT.search(safe) or TEMP_LOOSE.search(safe)
        if m:
            out["temp_c"] = float(m.group(1))
        elif TEMP_WORD.search(safe):
            # 'AMB' 처럼 수치 없이 서술한 경우 — 기재는 되어 있다
            out["temp_c"] = "AMB"
    if out["pressure"] is None:
        m = PRESS_PAT.search(safe) or PRESS_WORD.search(safe)
        if m:
            out["pressure"] = m.group(0)
    if out["fluid"] is None:
        m = FLUID_HINT.search(safe)
        if m:
            # 매치를 포함하는 '항목' 하나만 쓴다. 주변을 넓게 자르면
            # 유체 필드에 문자열 전체가 들어간다.
            owner = next((p for p in parts if m.group(0) in p), None)
            out["fluid"] = (owner or m.group(0)).strip()
    return out
