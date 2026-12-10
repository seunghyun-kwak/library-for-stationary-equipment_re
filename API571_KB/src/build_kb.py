# -*- coding: utf-8 -*-
"""API 571 지식베이스 빌드.

data/api571_sections.json (PDF 추출 원문) + src/kb_meta.py (한글 판별 계층)
  -> data/api571_kb.json      : 통합 지식베이스 (프로그램이 읽는 단일 소스)
  -> docs/*.md                : 사람이 읽는 색인 (설비/재질/유체/증상별)

사용법: python src/build_kb.py
"""

from __future__ import annotations

import json
import re
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kb_meta import META
from taxonomy import (CATEGORY, EQUIPMENT, FLUID, MATERIAL, MORPHOLOGY, NDE,
                      category_of)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECTIONS = os.path.join(ROOT, "data", "api571_sections.json")
KB_OUT = os.path.join(ROOT, "data", "api571_kb.json")
DOCS = os.path.join(ROOT, "docs")


# 추출본 마지막 기구의 참고문헌 뒤에 부속서(ANNEX A 기술문의 안내·주문서 양식)가 붙어 있던 것을 끊는다
_ANNEX = re.compile(r"\s*(This page intentionally left blank\.?\s*)?ANNEX\s+[A-Z]\b.*$", re.S | re.I)


def _cut_annex(text: str) -> str:
    return _ANNEX.sub("", text or "").rstrip()


def load_sections() -> dict:
    with open(SECTIONS, encoding="utf-8") as f:
        secs = json.load(f)
    for s in secs:
        s["references"] = _cut_annex(s.get("references", ""))
    return {s["id"]: s for s in secs}


def validate(meta: dict, sections: dict) -> None:
    errs = []
    missing = set(sections) - set(meta)
    extra = set(meta) - set(sections)
    if missing:
        errs.append(f"메타 누락: {sorted(missing)}")
    if extra:
        errs.append(f"원문에 없는 메타: {sorted(extra)}")

    for dm_id, m in meta.items():
        for code in m.get("mat", []):
            if code not in MATERIAL:
                errs.append(f"{dm_id}: 알 수 없는 재질코드 {code}")
        for code in m.get("eq", []):
            if code not in EQUIPMENT:
                errs.append(f"{dm_id}: 알 수 없는 설비코드 {code}")
        for code in m.get("fluid", []):
            if code not in FLUID:
                errs.append(f"{dm_id}: 알 수 없는 유체코드 {code}")
        for code in m.get("morph", []):
            if code not in MORPHOLOGY:
                errs.append(f"{dm_id}: 알 수 없는 형상코드 {code}")
        for code in m.get("nde", []):
            if code not in NDE:
                errs.append(f"{dm_id}: 알 수 없는 검사기법코드 {code}")
        for ref in m.get("confuse", []):
            if ref not in meta:
                errs.append(f"{dm_id}: 존재하지 않는 감별대상 {ref}")

    if errs:
        raise SystemExit("검증 실패:\n  " + "\n  ".join(errs))


def _with_cmo(mats: list) -> list:
    """탄소강(CS)과 Cr-Mo 저합금강(LAS)을 둘 다 대상으로 적은 기구는 C-0.5Mo 강(CMo)도 대상이다.

    API 571 은 'carbon and low alloy steels' 로 묶어 적고 C-0.5Mo 는 그 사이에 든다. 메타에 CMo 를
    기구마다 적지 않아 열교환기 A209-T1a 튜브가 보일러수 부식·CUI·가성 부식 등 30개 기구에서
    '재질 불일치' 로 배제됐다(2026-11-23). CS 만, LAS 만 적은 기구(템퍼 취화 등)는 건드리지 않는다."""
    if "CS" in mats and "LAS" in mats and "CMo" not in mats and "ALL" not in mats:
        i = mats.index("CS") + 1
        return list(mats[:i]) + ["CMo"] + list(mats[i:])
    return list(mats)


def build() -> list[dict]:
    sections = load_sections()
    validate(META, sections)

    kb = []
    for dm_id, sec in sections.items():
        m = META[dm_id]
        cat = category_of(dm_id)
        kb.append({
            "id": dm_id,
            "title_en": sec["title"],
            "title_ko": m["ko"],
            "abbr": m["abbr"],
            "category": cat,
            "category_ko": CATEGORY[cat],
            "summary_ko": m["summary"],

            # 판별용 구조화 속성
            "materials": _with_cmo(m.get("mat", [])),
            "materials_note": m.get("mat_note", ""),
            "equipment": m.get("eq", []),
            "fluids": m.get("fluid", []),
            "temp_c": list(m["temp"]) if m.get("temp") else None,
            "temp_soft": bool(m.get("temp_soft")),
            "latent": bool(m.get("latent")),
            "dissimilar": bool(m.get("dissimilar")),
            "temp_steep": bool(m.get("temp_steep")),
            "needs_context": bool(m.get("needs_context")),
            "temp_note": m.get("temp_note", ""),
            "morphology": m.get("morph", []),
            "keywords": m.get("kw", []),
            "nde": m.get("nde", []),
            "key_points": m.get("key", []),
            "confuse_with": m.get("confuse", []),

            # API 571 원문 (영문)
            "api571": {
                "description": sec.get("description", ""),
                "affected_materials": sec.get("affected_materials", ""),
                "critical_factors": sec.get("critical_factors", ""),
                "affected_units": sec.get("affected_units", ""),
                "appearance": sec.get("appearance", ""),
                "prevention": sec.get("prevention", ""),
                "inspection": sec.get("inspection", ""),
                "related_mechanisms": sec.get("related_mechanisms", ""),
                "references": sec.get("references", ""),
            },
        })

    kb.sort(key=lambda e: [int(p) for p in e["id"].split(".")])
    return kb


# ------------------------------------------------------------------ 문서 생성
def _link(e: dict) -> str:
    return f"`{e['id']}` **{e['title_ko']}** ({e['abbr']})"


def _temp_str(e: dict) -> str:
    t = e["temp_c"]
    if not t:
        return "온도 무관"
    lo, hi = t
    if lo is not None and hi is not None:
        return f"{lo}~{hi}℃"
    if lo is not None:
        return f"{lo}℃ 이상"
    if hi is not None:
        return f"{hi}℃ 이하"
    return "조건부"


def write_catalog(kb: list[dict]) -> None:
    lines = ["# API 571 손상기구 전체 카탈로그 (66종)", "",
             "> API RP 571 (2nd Ed., 2011) 기반. 각 항목의 영문 원문은 `data/api571_kb.json`에 함께 보관되어 있다.", ""]
    by_cat: dict[str, list] = {}
    for e in kb:
        by_cat.setdefault(e["category"], []).append(e)

    for cat, label in CATEGORY.items():
        if cat not in by_cat:
            continue
        lines += [f"## {label}", ""]
        for e in by_cat[cat]:
            lines += [
                f"### {e['id']} {e['title_ko']} — {e['title_en']}",
                "",
                e["summary_ko"],
                "",
                f"- **재질**: {', '.join(MATERIAL[c] for c in e['materials'])}"
                + (f"  \n  ↳ {e['materials_note']}" if e["materials_note"] else ""),
                f"- **설비**: {', '.join(EQUIPMENT[c] for c in e['equipment'])}",
                f"- **유체·환경**: {', '.join(FLUID[c] for c in e['fluids'])}",
                f"- **온도**: {_temp_str(e)}"
                + (f" — {e['temp_note']}" if e["temp_note"] else ""),
                f"- **손상 형상**: {', '.join(MORPHOLOGY[c] for c in e['morphology'])}",
                f"- **확인 검사법**: {', '.join(NDE[c] for c in e['nde'])}",
                "",
                "**판별 포인트**",
                "",
            ]
            lines += [f"{i}. {k}" for i, k in enumerate(e["key_points"], 1)]
            if e["confuse_with"]:
                names = ", ".join(
                    f"{c}({next(x['title_ko'] for x in kb if x['id'] == c)})"
                    for c in e["confuse_with"])
                lines += ["", f"**감별 대상**: {names}"]
            lines += ["", "---", ""]

    _write("DM_CATALOG.md", lines)


def write_index(kb: list[dict], field: str, labels: dict, title: str,
                filename: str, intro: str) -> None:
    lines = [f"# {title}", "", intro, ""]
    for code, label in labels.items():
        hits = [e for e in kb if code in e[field]]
        if not hits and code != "ALL":
            continue
        # ALL(전 재질) 표시가 붙은 기구는 모든 재질 목록에도 함께 나와야 한다
        if field == "materials" and code != "ALL":
            hits = hits + [e for e in kb if "ALL" in e["materials"] and e not in hits]
        if not hits:
            continue
        lines += [f"## {label}", "",
                  "| ID | 손상기구 | 온도 조건 | 한 줄 요약 |",
                  "|---|---|---|---|"]
        for e in sorted(hits, key=lambda x: [int(p) for p in x["id"].split(".")]):
            summary = e["summary_ko"].split(". ")[0]
            lines.append(f"| {e['id']} | **{e['title_ko']}** ({e['abbr']}) "
                         f"| {_temp_str(e)} | {summary} |")
        lines.append("")
    _write(filename, lines)


def write_symptom_index(kb: list[dict]) -> None:
    lines = [
        "# 증상(손상 형상)별 손상기구 색인",
        "",
        "검사 소견에 기록된 **눈에 보이는 현상**에서 출발해 후보 손상기구를 좁히는 표.",
        "형상만으로는 확정할 수 없으므로, 후보를 추린 뒤 반드시 **재질 · 온도 · 유체**로 교차 검증한다.",
        "",
    ]
    for code, label in MORPHOLOGY.items():
        hits = [e for e in kb if code in e["morphology"]]
        if not hits:
            continue
        lines += [f"## {label}", "",
                  "| ID | 손상기구 | 필요 재질 | 필요 환경 | 온도 |",
                  "|---|---|---|---|---|"]
        for e in sorted(hits, key=lambda x: [int(p) for p in x["id"].split(".")]):
            mats = ", ".join(e["materials"][:4]) or "-"
            fls = ", ".join(f for f in e["fluids"] if f != "NONE")[:60] or "환경 무관"
            lines.append(f"| {e['id']} | **{e['title_ko']}** | {mats} | {fls} "
                         f"| {_temp_str(e)} |")
        lines.append("")
    _write("INDEX_by_symptom.md", lines)


def _write(name: str, lines: list[str]) -> None:
    os.makedirs(DOCS, exist_ok=True)
    path = os.path.join(DOCS, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")
    print(f"  - docs/{name}")


def main() -> None:
    kb = build()
    os.makedirs(os.path.dirname(KB_OUT), exist_ok=True)
    with open(KB_OUT, "w", encoding="utf-8") as f:
        json.dump(kb, f, ensure_ascii=False, indent=1)
    print(f"지식베이스 {len(kb)}건 -> data/api571_kb.json")

    print("색인 문서 생성:")
    write_catalog(kb)
    write_index(kb, "equipment", EQUIPMENT, "설비종류별 손상기구 색인",
                "INDEX_by_equipment.md",
                "검사 대상 설비가 정해졌을 때 **무엇을 의심하고 무엇을 찾아야 하는지** 미리 좁히는 표.")
    write_index(kb, "materials", MATERIAL, "재질별 손상기구 색인",
                "INDEX_by_material.md",
                "설비 재질(자재사양서·PMI 결과)로부터 가능한 손상기구를 좁히는 표. "
                "`ALL`(전 재질) 항목은 모든 재질 절에 함께 표시된다.")
    write_index(kb, "fluids", FLUID, "유체·환경별 손상기구 색인",
                "INDEX_by_fluid.md",
                "취급 유체와 운전 환경으로부터 가능한 손상기구를 좁히는 표. "
                "공정 흐름도(PFD)와 함께 보면 누락을 줄일 수 있다.")
    write_symptom_index(kb)


if __name__ == "__main__":
    main()
