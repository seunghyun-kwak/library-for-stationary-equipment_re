# -*- coding: utf-8 -*-
"""검사결과 파일(Excel / CSV) 일괄 판정.

현장 보고서마다 열 이름이 제각각이므로 열 제목을 표준 필드로 자동 매핑한 뒤,
각 행을 dm_screener.screen() 이 받는 case 로 변환한다.

열 매핑 결과는 그대로 반환하여 화면에서 사용자가 확인·신뢰할 수 있게 한다.
"""
import csv
import io
import re

import dm_screener as dm

# 표준 필드 → 열 제목 후보 (공백/기호 제거 후 부분일치, 대소문자 무시)
COLUMN_HINTS = {
    "tag":         ["설비번호", "설비번호", "tag", "태그", "equipmentno", "장치번호",
                    "관리번호", "설비id", "번호"],
    "equipment":   ["설비유형", "설비종류", "설비명", "설비", "장치", "equipment",
                    "품명", "type"],
    "material":    ["재질사양", "재질", "재료", "material", "matl"],
    "temperature": ["운전온도", "설계온도", "온도", "temperature", "temp"],
    "service":     ["유체", "서비스", "service", "취급물질", "운전조건", "공정",
                    "fluid", "물질", "환경"],
    "finding":     ["검사결과", "점검결과", "판정내용", "손상내용", "특이사항", "손상",
                    "지시", "finding", "result", "damage", "내용"],
    "location":    ["발생위치", "검사부위", "부위", "위치", "location", "지점"],
    "nde":         ["검사방법", "검사기법", "검사종류", "시험방법", "nde", "method"],
    "remark":      ["비고", "특기사항", "remark", "note"],
}

# 판정 텍스트를 만들 때 붙이는 라벨 (엔진이 문맥을 잡을 수 있도록)
_LABEL = {
    "equipment": "설비",
    "material": "재질",
    "service": "유체·환경",
    "location": "발생위치",
    "nde": "검사방법",
    "finding": "검사결과",
    "remark": "비고",
}

MAX_ROWS = 500


def _norm_header(h):
    return re.sub(r"[\s_\-()\[\]/·.]+", "", str(h or "")).lower()


def map_columns(headers):
    """열 제목 리스트 → {표준필드: 열 인덱스}. 더 구체적으로 일치한 열을 우선한다."""
    norm = [_norm_header(h) for h in headers]
    mapping, used = {}, set()
    for field, hints in COLUMN_HINTS.items():
        best, best_len = None, -1
        for i, h in enumerate(norm):
            if i in used or not h:
                continue
            for hint in hints:
                hn = _norm_header(hint)
                if hn and (hn == h or hn in h) and len(hn) > best_len:
                    best, best_len = i, len(hn)
        if best is not None:
            mapping[field] = best
            used.add(best)
    return mapping


def _cell(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def _rows_to_records(headers, rows):
    mapping = map_columns(headers)
    if not mapping:
        raise ValueError(
            "검사결과 열을 찾지 못했습니다. 첫 행에 '설비 / 재질 / 온도 / 유체 / "
            "검사결과' 같은 열 제목이 있는지 확인해 주세요.")
    mapped_idx = set(mapping.values())
    records = []
    for r in rows:
        cells = [_cell(c) for c in r]
        if not any(cells):
            continue
        rec = {f: (cells[i] if i < len(cells) else "") for f, i in mapping.items()}
        # 매핑되지 않은 열도 버리지 않고 비고로 합쳐 판정 근거에 포함시킨다
        extra = [cells[i] for i in range(len(cells))
                 if i not in mapped_idx and cells[i]]
        if extra:
            rec["remark"] = (rec.get("remark", "") + " " + " ".join(extra)).strip()
        records.append(rec)
        if len(records) >= MAX_ROWS:
            break
    return records, mapping, [str(h or "") for h in headers]


def read_csv(data_bytes):
    text = None
    for enc in ("utf-8-sig", "cp949", "euc-kr", "utf-8"):
        try:
            text = data_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("CSV 인코딩을 판별할 수 없습니다 (UTF-8 또는 CP949로 저장해 주세요).")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError("빈 파일입니다.")
    return _rows_to_records(rows[0], rows[1:])


def read_excel(data_bytes):
    try:
        import openpyxl
    except ImportError:
        raise ValueError("openpyxl 이 설치되어 있지 않아 엑셀 파일을 읽을 수 없습니다.")
    wb = openpyxl.load_workbook(io.BytesIO(data_bytes), data_only=True, read_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
    finally:
        wb.close()
    if not rows:
        raise ValueError("빈 시트입니다.")
    # 제목 행 찾기 — 앞 10행 중 표준 필드가 가장 많이 매핑되는 행
    best_i, best_n = 0, -1
    for i, r in enumerate(rows[:10]):
        n = len(map_columns(r))
        if n > best_n:
            best_i, best_n = i, n
    return _rows_to_records(rows[best_i], rows[best_i + 1:])


def read_any(filename, data_bytes):
    name = (filename or "").lower()
    if name.endswith(".csv"):
        return read_csv(data_bytes)
    if name.endswith((".xlsx", ".xlsm")):
        return read_excel(data_bytes)
    if name.endswith(".xls"):
        raise ValueError("구형 .xls 형식은 지원하지 않습니다. .xlsx 로 저장 후 올려 주세요.")
    raise ValueError("지원하지 않는 형식입니다 (.xlsx / .csv 만 가능).")


def record_to_case(rec):
    """행 1건 → screen() 입력 case.

    설비/재질/유체는 별도 코드로 강제하지 않고 라벨을 붙인 문장으로 넘긴다.
    dm_screener 가 별칭 사전으로 직접 인식하며, 부정 표현("균열 없음")도
    split_clauses 가 처리한다.
    """
    parts = []
    for field in ("equipment", "material", "service", "location", "nde",
                  "finding", "remark"):
        v = (rec.get(field) or "").strip()
        if v:
            parts.append("%s: %s" % (_LABEL[field], v))
    temp = rec.get("temperature")
    temp_c = None
    if temp:
        m = re.search(r"-?\d+(?:\.\d+)?", str(temp))
        if m:
            temp_c = float(m.group())
            # 화씨로 적힌 경우 변환
            if re.search(r"°?\s*F\b", str(temp), re.I):
                temp_c = (temp_c - 32) * 5.0 / 9.0
    return {
        "tag": rec.get("tag", ""),
        "text": ". ".join(parts),
        "equipment": [], "materials": [], "fluids": [],
        "temp_c": temp_c,
        "pressure": None, "year": None, "photos": [],
    }


def judge_records(records, kb=None, top=3):
    """행 목록을 일괄 판정한다."""
    kb = kb or dm.load_kb()
    out = []
    for i, rec in enumerate(records):
        case = record_to_case(rec)
        res = dm.screen(case, kb=kb, top=top)
        cands = res.get("candidates", [])
        best = cands[0] if cands else None
        out.append({
            "row": i + 1,
            "tag": rec.get("tag", ""),
            "input": rec,
            "temp_c": case["temp_c"],
            "top": [{
                "id": c["id"],
                "title_ko": c["title_ko"],
                "abbr": c.get("abbr", ""),
                "score": round(c["score"], 1),
                "confidence": c.get("confidence", ""),
                "evidence": c.get("evidence", [])[:4],
                "nde": c.get("nde", []),
            } for c in cands],
            "verdict": (best["title_ko"] if best else "판정 불가"),
            "verdict_id": (best["id"] if best else ""),
            "score": (round(best["score"], 1) if best else 0.0),
            "confidence": (best.get("confidence", "") if best else "정보부족"),
            "next_nde": (res.get("next_checks") or {}).get("nde", [])[:4],
            "next_data": (res.get("next_checks") or {}).get("data", [])[:4],
            "differentials": [d.get("label", "") for d in res.get("differentials", [])],
        })
    return out


def judge_file(filename, data_bytes, kb=None, top=3):
    records, mapping, headers = read_any(filename, data_bytes)
    if not records:
        raise ValueError("판정할 데이터 행이 없습니다.")
    results = judge_records(records, kb=kb, top=top)
    return {
        "headers": headers,
        "mapping": {k: headers[v] if v < len(headers) else "" for k, v in mapping.items()},
        "count": len(results),
        "results": results,
    }


TEMPLATE_ROWS = [
    ["설비번호", "설비유형", "재질", "운전온도(C)", "유체·환경", "검사결과", "발생위치", "검사방법"],
    ["E-101", "열교환기", "STS 304", "80", "냉각수, 염화물 함유",
     "표면에 분기형 균열 다수, PT 지시 확인", "용접부 인근", "PT"],
    ["P-201", "배관", "탄소강 A106", "120", "보온 시공 구간, 옥외",
     "보온재 제거 후 외면 국부 감육 및 점부식 확인", "보온재 하부 서포트", "육안, 두께측정"],
    ["F-101", "가열로 튜브", "5Cr-0.5Mo", "340", "황분 함유 유분",
     "전면 균일 감육, 회흑색 스케일 형성, 균열 없음", "", "두께측정"],
    ["V-301", "압력용기", "탄소강", "40", "사워워터, 습성 H2S",
     "내면 블리스터 다수 및 내부 계단형 균열 지시", "용접부 근처", "AUT"],
]


def template_csv_bytes():
    buf = io.StringIO()
    w = csv.writer(buf)
    for r in TEMPLATE_ROWS:
        w.writerow(r)
    return ("﻿" + buf.getvalue()).encode("utf-8")
