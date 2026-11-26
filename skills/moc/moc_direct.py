"""EDISON 변경관리(MOC/EWR) 를 설비 번호·EWR 번호로 조회한다. 호출 통로는 skills/ptw/ptw_direct.py 의 Session 을 그대로 쓴다.

사용:
  py -3.12 -X utf8 skills/moc/moc_direct.py search C1-DA101BM            # 설비 번호로 MOC_MAIN 제목·개요·방안·효과 텍스트 검색(최신 버전만) → 표
  py -3.12 -X utf8 skills/moc/moc_direct.py detail EWR150252             # 본문 네 서술문 + 단계별 결재 + 첨부 목록 + 가동전점검 요약
  py -3.12 -X utf8 skills/moc/moc_direct.py attach EWR150252 EWR140468   # 첨부 목록만(여러 건)
  ... --json                                                             # 표 대신 원본 행

설비 번호 검색 규칙: 태그 C1-DA101BM → 'C1-DA101BM', 'DA101BM', 'DA-101BM', 'DA101B', 'DA-101B' 순으로 변형을 만들어
  SUBJECT/OUTLINE/PLAN/EFFECT 에 LIKE 로 건다. 전체 태그가 들어 있으면 '정확', 변형만 걸리면 '유사'(다른 공장 같은 번호일 수 있음).
주의: EWR_ID = EWR_NO + VER_SN(3자리) 라 같은 EWR 이 버전마다 행이 있다 → MAX(VER_SN) 만. DEL_YN='N' 필수.
      MOC_APPR_DETAIL(결재자 사번·이름) 은 PII 라 읽지 않는다. 날짜는 varchar(8) YYYYMMDD.
      첨부 FILE_PATH 는 MOC 서버 내부 상대경로(\\MIG\\ZTMOC1016\\<EWR_ID>_<단계>_<순번>_P\\) 라 공유폴더로는 못 연다.
      DWG 첨부는 파일이 아니라 EDISON 도면번호+Rev 참조(SIZE 0) → EDISON 도면 수집기(EDISON/collect_fms_drawings.py) 로 받는다.
"""
import asyncio
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ptw"))
from ptw_direct import Session  # noqa: E402

STAGE = {"MC010": "발의", "MC015": "예산Screening", "MC020": "공정검토", "MC021": "P&ID IF", "MC030": "환경안전인허가",
         "MC031": "환경안전인허가", "MC040": "상세설계", "MC050": "Pre As-Built", "MC060": "가동전점검", "MC070": "완료"}
REQ_FLAG = {"A": "일반", "B": "비상", "C": "임시", "D": "계획투자", "E": "비계획투자", "F": "증설", "G": "긴급", "H": "노후투자"}
APPR = {"2": "완료", "-1": "반려/취소", "1": "진행"}
TEXT_COLS = ("SUBJECT", "OUTLINE", "[PLAN]", "EFFECT")  # PLAN 은 MS SQL 예약어


def _q(s: str) -> str:
    return s.replace("'", "''")


def tag_variants(tag: str):
    """C1-DA101BM → [C1-DA101BM, DA101BM, DA-101BM, DA101B, DA-101B]. 숫자까지만 남기는 변형(DA101)은 너무 넓어 뺀다."""
    tag = tag.strip().upper()
    m = re.match(r"^(?:([A-Z0-9]+)-)?([A-Z]+)(\d+)([A-Z]*)$", tag)
    if not m:
        return [tag]
    _, typ, num, suf = m.groups()
    out = [tag]
    for k in range(len(suf), 0, -1):
        out += [f"{typ}{num}{suf[:k]}", f"{typ}-{num}{suf[:k]}"]
    if not suf:
        out += [f"{typ}{num}", f"{typ}-{num}"]
    seen, uniq = set(), []
    for v in out:
        if v not in seen:
            seen.add(v)
            uniq.append(v)
    return uniq


def _fmt_dt(s):
    return f"{s[:4]}-{s[4:6]}-{s[6:]}" if s and len(s) == 8 else (s or "")


async def _sql(sess, query: str):
    d = json.loads(await sess.call("sql", {"source": "edison", "db": "moc", "query": query}))
    if d.get("status") not in ("ok", "ok_empty"):
        raise RuntimeError(d.get("message") or d)
    return d.get("rows", [])


def _latest_filter(alias="m"):
    return (f"{alias}.DEL_YN='N' AND {alias}.VER_SN=(SELECT MAX(x.VER_SN) FROM MOC_MAIN x "
            f"WHERE x.EWR_NO={alias}.EWR_NO AND x.DEL_YN='N')")


async def search(sess, tag: str):
    vs = tag_variants(tag)
    cond = " OR ".join(f"m.{c} LIKE '%{_q(v)}%'" for v in vs for c in TEXT_COLS)
    exact = " OR ".join(f"m.{c} LIKE '%{_q(vs[0])}%'" for c in TEXT_COLS)
    rows = await _sql(sess, "SELECT m.EWR_NO, m.VER_SN, m.SUBJECT, m.REQ_FLAG, m.PRIORITY, m.NOW_PRC_CD, m.REJ_YN, "
                            f"m.STR_DT, m.FINISH_DT, CASE WHEN ({exact}) THEN 1 ELSE 0 END AS EXACT_HIT "
                            f"FROM MOC_MAIN m WHERE {_latest_filter()} AND ({cond}) ORDER BY m.STR_DT DESC")
    return vs, rows


def search_table(tag, vs, rows):
    head = f"MOC(EWR) 검색: {tag} — {len(rows)}건 (검색어 {', '.join(vs)}; 최신 버전만, 삭제 제외)"
    if not rows:
        return head
    out = [head, "", "| EWR | 요청일 | 완료일 | 구분 | 우선 | 단계 | 일치 | 제목 |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        stage = STAGE.get(r["NOW_PRC_CD"], r["NOW_PRC_CD"] or "")
        if r.get("REJ_YN") == "Y":
            stage += "(기각)"
        out.append(f"| {r['EWR_NO']} | {_fmt_dt(r['STR_DT'])} | {_fmt_dt(r['FINISH_DT'])} "
                   f"| {REQ_FLAG.get(r['REQ_FLAG'], r['REQ_FLAG'])} | {r['PRIORITY']} | {stage} "
                   f"| {'정확' if r['EXACT_HIT'] else '유사'} | {(r['SUBJECT'] or '(제목 없음)').strip()} |")
    out += ["", "일치=유사 는 변형 표기(예: DA-101B)만 걸린 것이라 다른 공장의 같은 번호일 수 있다. 본문은 `detail <EWR>`."]
    return "\n".join(out)


async def attachments(sess, ewr_nos):
    ids = ",".join(f"'{_q(e.upper())}'" for e in ewr_nos)
    return await _sql(sess, "SELECT m.EWR_NO, r.PRC_CD, a.ATTACH_ID, a.SEQ, a.FILE_NAME_ORIGINAL, a.MIME, a.SIZE, a.FILE_PATH "
                            "FROM MOC_MAIN m JOIN MOC_PRC_RSLT r ON r.EWR_ID=m.EWR_ID "
                            "JOIN MOC_ATTACH a ON a.ATTACH_ID=r.ATTACH_ID "
                            f"WHERE {_latest_filter()} AND a.DEL_YN='N' AND m.EWR_NO IN ({ids}) "
                            "ORDER BY m.EWR_NO, r.PRC_CD, a.ATTACH_ID, a.SEQ")


_DWG = re.compile(r"^(?P<docno>[A-Z0-9-]+)\.DWG\(Rev\.(?P<rev>\d+)\)$", re.I)


def attach_table(rows, header=True):
    out = [f"첨부 {len(rows)}건"] if header else []
    out += ["| EWR | 단계 | 파일 | 형식 | 크기 | 받는 길 |", "|---|---|---|---|---|---|"]
    for r in rows:
        name = r["FILE_NAME_ORIGINAL"] or ""
        m = _DWG.match(name)
        if m:
            how = f"EDISON 도면 {m['docno']} Rev.{m['rev']} 참조(파일 아님) → 도면 수집기"
            size = "-"
        else:
            how = f"moc_fetch.py --attach {r['ATTACH_ID']}:{r['SEQ']} (MOC 웹 세션, DRM 이면 /krm)"
            size = f"{(r['SIZE'] or 0) / 1024:,.0f} KB"
        out.append(f"| {r['EWR_NO']} | {STAGE.get(r['PRC_CD'], r['PRC_CD'])} | {name} | {r['MIME']} | {size} | {how} |")
    return "\n".join(out)


async def detail(sess, ewr_no: str):
    e = _q(ewr_no.upper().replace("-", ""))
    main = await _sql(sess, "SELECT m.EWR_ID, m.EWR_NO, m.VER_SN, m.SUBJECT, m.REQ_FLAG, m.PRIORITY, m.NOW_PRC_CD, "
                            "m.REJ_YN, m.REJ_DT, m.RISK_YN, m.RISK_SCORE, m.SOP_YN, m.STR_DT, m.CSF_DT, m.LTR_DT, "
                            "m.EFAS_DT, m.FINISH_DT, m.OUTLINE, m.[PLAN] AS PLAN_TXT, m.MAIN_RISK, m.EFFECT "
                            f"FROM MOC_MAIN m WHERE {_latest_filter()} AND m.EWR_NO='{e}'")
    if not main:
        return None
    mrow = main[0]
    eid = _q(mrow["EWR_ID"])
    appr = await _sql(sess, "SELECT PRC_CD, SUB_PRC_CD, APPR_STATUS, APPROVAL_DT, TITLE FROM MOC_APPR_STATUS "
                            f"WHERE EWR_ID='{eid}' ORDER BY PRC_CD, APPROVAL_DT")
    att = await attachments(sess, [mrow["EWR_NO"]])
    poc = await _sql(sess, f"SELECT FINISH_YN, COUNT(*) AS N FROM MOC_POC WHERE EWR_ID='{eid}' GROUP BY FINISH_YN")
    return {"main": mrow, "approvals": appr, "attachments": att, "poc": poc}


def _para(label, text):
    text = (text or "").strip()
    if not text or text in ("-", "+ 특이사항 없음"):
        return [f"**{label}:** {text or '(없음)'}"]
    return [f"**{label}:**", "```", text, "```"]


def detail_table(d):
    m = d["main"]
    stage = STAGE.get(m["NOW_PRC_CD"], m["NOW_PRC_CD"])
    rej = f" · 기각 {_fmt_dt(m['REJ_DT'])}" if m.get("REJ_YN") == "Y" else ""
    out = [f"## {m['EWR_NO']} (v{m['VER_SN']}) {(m['SUBJECT'] or '(제목 없음)').strip()}",
           f"구분 {REQ_FLAG.get(m['REQ_FLAG'], m['REQ_FLAG'])} · 우선순위 {m['PRIORITY']} · 현재 단계 {stage}{rej}",
           f"요청일 {_fmt_dt(m['STR_DT'])} · 착공예정 {_fmt_dt(m['CSF_DT']) or '-'} · 필수종료 {_fmt_dt(m['LTR_DT']) or '-'} "
           f"· 가동일 {_fmt_dt(m['EFAS_DT']) or '-'} · 최종완료 {_fmt_dt(m['FINISH_DT']) or '-'}",
           f"위험성평가 대상 {m['RISK_YN']} (점수 {m['RISK_SCORE']}) · SOP 검토 {m['SOP_YN']}", ""]
    out += _para("변경개요", m["OUTLINE"]) + _para("개선방안", m["PLAN_TXT"])
    out += _para("주요위험성", m["MAIN_RISK"]) + _para("변경효과", m["EFFECT"])
    out += ["", "**단계별 결재**", "| 단계 | 상태 | 결재일 | 제목 |", "|---|---|---|---|"]
    for a in d["approvals"]:
        st = str(a["APPR_STATUS"] if a["APPR_STATUS"] is not None else "")
        out.append(f"| {STAGE.get(a['PRC_CD'], a['PRC_CD'])} ({a['PRC_CD']}) | {APPR.get(st, st)} "
                   f"| {(a['APPROVAL_DT'] or '')[:10]} | {a['TITLE'] or ''} |")
    poc = {p["FINISH_YN"]: p["N"] for p in d["poc"]}
    if poc:
        out += ["", f"가동전점검(PSSR) 항목 {sum(poc.values())}개 — 완료 {poc.get('Y', 0)}, 미완료 {poc.get('N', 0)}"]
    out += ["", "**첨부**", attach_table(d["attachments"], header=False) if d["attachments"] else "(없음)"]
    return "\n".join(out)


async def main(argv):
    mode, rest = argv[0], [a for a in argv[1:] if not a.startswith("--")]
    as_json = "--json" in argv
    async with Session() as sess:
        if mode == "search":
            vs, rows = await search(sess, rest[0])
            print(json.dumps({"variants": vs, "rows": rows}, ensure_ascii=False, indent=2) if as_json
                  else search_table(rest[0], vs, rows))
        elif mode == "detail":
            d = await detail(sess, rest[0])
            if d is None:
                print(f"{rest[0]}: MOC_MAIN 에 없음(삭제 제외)")
                return
            print(json.dumps(d, ensure_ascii=False, indent=2) if as_json else detail_table(d))
        elif mode == "attach":
            rows = await attachments(sess, rest)
            print(json.dumps(rows, ensure_ascii=False, indent=2) if as_json else attach_table(rows))
        else:
            sys.exit(__doc__)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    try:
        asyncio.run(main(sys.argv[1:]))
    except* RuntimeError as eg:  # 세션 닫힘 소음 대신 서버 메시지만
        sys.exit(chr(10).join(f"오류: {e}" for e in eg.exceptions))
