"""사내 MCP(chemi-apps) 도구를 Cowork 브리지의 outputSchema 검증을 건너뛰고 직접 부른다.

용도: Cowork 안에서 htc-mcp 도구가 "outputSchema defined but no structured output returned" 로 막힐 때.
      같은 keycloak 토큰(내 계정, 플러그인이 한 번 로그인해 둔 refresh token)·같은 upstream·같은 도구다.
      바뀌는 건 호출 함수뿐 — mcp 1.28 의 ClientSession.call_tool 은 응답을 outputSchema 로 검사해 text 전용
      응답을 버리지만, send_request(CallToolRequest) 는 원시 결과를 그대로 돌려준다.

사용:
  py -3.12 -X utf8 skills/ptw/ptw_direct.py she_work_permits '{"date_from":"2026-11-26","gongmu_dept":"설비검사팀"}'
  py -3.12 -X utf8 skills/ptw/ptw_direct.py she_work_permits '{...}' --table      # 최종 보고 형식(머리말+고정/회전 묶음 표) — 그대로 사용자에게 보여 준다
  py -3.12 -X utf8 skills/ptw/ptw_direct.py she_work_permits '{...}' --all --table  # 설비·오더 이력처럼 많은 건은 cursor 로 끝까지(연도별 표)
  py -3.12 -X utf8 skills/ptw/ptw_direct.py she_work_permit_stats '{"group_by":"dept","date_from":"2026-11-01"}'

속도(2026-11-26 실측): 플러그인 server.py 적재 2.7s + 토큰 0.4s + 세션 열기 1.5s 는 실행마다 고정(약 4.5s).
      조회는 하루치 0.4s, 한 해 0.8~1.6s, 여러 해를 한 번에 물으면 쪽당 6s(서버가 전체 범위를 세느라 느림).
      그래서 --all 은 연도별로 잘라 세션 하나에서 동시에 받는다(7년 129건: 15.9s → 약 9s). 더 줄이려면 상주 프로세스가 필요.
조건: ~/.claude/plugins/cache/htc-plugins/htc-mcp/<버전>/server/server.py (플러그인 브리지) 와
      ~/.claude/htc-mcp/token.json (refresh token) 이 있어야 한다. 없으면 브라우저 device flow 로그인을 띄운다.
"""
import asyncio
import json
import sys
import time
from pathlib import Path

PLUGIN = Path.home() / ".claude/plugins/cache/htc-plugins/htc-mcp"


def _server_dir():
    vers = sorted(p for p in PLUGIN.iterdir() if (p / "server/server.py").exists()) if PLUGIN.exists() else []
    if not vers:
        sys.exit(f"htc-mcp 플러그인 브리지를 못 찾음: {PLUGIN}")
    return vers[-1] / "server"


sys.path.insert(0, str(_server_dir()))
import server  # noqa: E402  — deps 경로 설정 + fetch_token/UPSTREAM
from mcp import ClientSession  # noqa: E402
from mcp.client.streamable_http import streamablehttp_client  # noqa: E402
from mcp.types import CallToolRequest, CallToolRequestParams, CallToolResult, ClientRequest  # noqa: E402


class Session:
    """upstream MCP 세션 하나를 열어 두고 여러 번 부른다(쪽 넘김·여러 도구). 토큰은 플러그인 server.fetch_token 그대로."""

    async def __aenter__(self):
        token, _ = await server.fetch_token()
        self._http = streamablehttp_client(server.UPSTREAM, headers={"Authorization": f"Bearer {token}"})
        r, w, _ = await self._http.__aenter__()
        self._sess = ClientSession(r, w)
        self.s = await self._sess.__aenter__()
        await self.s.initialize()
        return self

    async def __aexit__(self, *a):
        await self._sess.__aexit__(*a)
        await self._http.__aexit__(*a)

    async def call(self, tool: str, args: dict) -> str:
        res = await self.s.send_request(
            ClientRequest(CallToolRequest(method="tools/call",
                                          params=CallToolRequestParams(name=tool, arguments=args))),
            CallToolResult)
        return "".join(getattr(c, "text", "") for c in res.content)


async def call(tool: str, args: dict) -> str:
    async with Session() as s:
        return await s.call(tool, args)


import re

_CLASS_SHORT = {"고소작업": "고소", "밀폐공간작업": "밀폐", "방사선작업": "방사선", "일반화기작업": "일반화기",
                "유사화기작업": "유사화기", "화기작업": "화기", "검사/점검": "검사/점검", "굴착작업": "굴착",
                "전기작업": "전기", "중장비작업": "중장비"}
_ROTATING = re.compile(r"회전기계|진동\s*점검|윤활|오일|Grease|그리스", re.I)
_RISK_PAREN = re.compile(r"\s*[\(（][^()（）]*?(?:RR\s*\d|\d\s*[,/.]\s*\d)[^()（）]*[\)）]\s*[,，]?")
_RR = re.compile(r"RR\s*(\d)")


def _short_content(text: str):
    """위험성평가 괄호 '(비계,추락,2,1,RR3)' 를 어디에 있든 떼고 RR 등급을 따로 돌려준다(괄호 없이 적힌 RR 도 등급만 줍는다)."""
    t = (text or "").replace("\n", " ").strip()
    g = _RR.search(t)
    rr = f"RR{g.group(1)}" if g else ""
    t = _RISK_PAREN.sub(" ", t)
    t = re.sub(r"\s*\*?[^\s*()]*?(?:,[^\s,()]+){2,},?\s*RR\s*\d\s*$", "", t)   # 괄호 없는 꼬리 '*Grating,방사선,2,1,RR3'
    return re.sub(r"\s{2,}", " ", t).strip(" ,，"), rr


def _vendor(name: str) -> str:
    return re.sub(r"\(주\)|㈜|주식회사", "", name or "").strip()


def permit_table(d: dict) -> str:
    """최종 보고 형식 — 머리말(건수·상태·종류) + 고정기계/회전기계 두 묶음 표."""
    rows = list(d.get("rows") or [])
    rng = d.get("applied_range") or {}
    period = rng.get("from", "") + ("" if rng.get("from") == rng.get("to") else f" ~ {rng.get('to', '')}")
    out = []
    head = f"기간 {period} · 조건에 맞는 허가서 {d.get('total_matched')}건"
    if d.get("has_more"):
        head += f" (이 중 {len(rows)}건만 받음 — --all 로 끝까지 받을 것)"
    elif d.get("slices", 1) > 1 or d.get("pages", 1) > 1:
        head += f" ({d.get('slices', 1)}개 구간·{d.get('pages', 1)}쪽으로 전부 받음)"
    out.append(head)
    if rows:
        from collections import Counter
        st = Counter(r.get("WORK_STATE_NAME") or "" for r in rows)
        cl = Counter(_CLASS_SHORT.get(r.get("WORK_CLASS_NAME") or "", r.get("WORK_CLASS_NAME") or "") for r in rows)
        out.append("상태: " + ", ".join(f"{k} {v}" for k, v in st.most_common()))
        out.append("종류: " + ", ".join(f"{k} {v}" for k, v in cl.most_common()))
    multi_state = len({r.get("WORK_STATE_NAME") for r in rows}) > 1
    multi_day = rng.get("from") != rng.get("to")
    if multi_day:   # 설비·오더 이력 — 날짜 열을 두고 연도별(최근 먼저)로 묶는다
        rows.sort(key=lambda r: (r.get("WORK_DATE") or "", r.get("WORK_PERMIT_NO") or 0), reverse=True)
        groups = {}
        for r in rows:
            groups.setdefault((r.get("WORK_DATE") or "")[:4] + "년", []).append(r)
    else:           # 하루치 팀 현황 — 고정기계/회전기계
        groups = {"고정기계·배관 검사": [], "회전기계 진동·윤활": []}
        for r in rows:
            key = "회전기계 진동·윤활" if _ROTATING.search((r.get("WORK_CONTENT") or "") + " " + (r.get("SAP_WORK_CONTENT") or "")) else "고정기계·배관 검사"
            groups[key].append(r)
    cols = ["허가서", "종류", "허가부서", "설비", "오더", "업체", "인원", "담당", "RR", "내용"]
    if multi_state:
        cols.insert(2, "상태")
    if multi_day:
        cols.insert(1, "날짜")
    for name, rs in groups.items():
        if not rs:
            continue
        out.append(f"\n**{name} ({len(rs)}건)**\n")
        out.append("| " + " | ".join(cols) + " |")
        out.append("|" + "---|" * len(cols))
        for r in rs:
            content, rr = _short_content(r.get("WORK_CONTENT"))
            cells = [str(r.get("WORK_PERMIT_NO") or ""),
                     _CLASS_SHORT.get(r.get("WORK_CLASS_NAME") or "", r.get("WORK_CLASS_NAME") or ""),
                     r.get("PERMIT_DEPT_NAME") or "", r.get("SAP_WORK_EQUIP") or "", str(r.get("WO_NUMBER") or ""),
                     _vendor(r.get("PERFORMER")), str(r.get("WORKER_COUNT") or ""), r.get("WORK_CHARGER_NAME") or "",
                     rr, content[:70]]
            if multi_state:
                cells.insert(2, r.get("WORK_STATE_NAME") or "")
            if multi_day:
                cells.insert(1, r.get("WORK_DATE") or "")
            out.append("| " + " | ".join(c.replace("|", "／") for c in cells) + " |")
    out.append(f"\n범위: {d.get('scope')} · 조회 {str(d.get('as_of', ''))[:16]}")
    return "\n".join(out)


def _year_slices(date_from: str, date_to: str):
    """기간을 연 단위로 자른다(서버는 긴 기간 한 번 조회에 6s, 한 해 조회에 0.9s — 2026-11-26 실측)."""
    def norm(d):
        d = d.replace("-", "")
        return f"{d[:4]}-{d[4:6]}-{d[6:8]}"
    f, t = norm(date_from), norm(date_to)
    y0, y1 = int(f[:4]), int(t[:4])
    if y0 == y1:
        return [(f, t)]
    out = [(f, f"{y0}-12-31")]
    out += [(f"{y}-01-01", f"{y}-12-31") for y in range(y0 + 1, y1)]
    out.append((f"{y1}-01-01", t))
    return out


async def _fetch_slice(sess, tool, args, max_pages=50):
    """한 구간을 cursor 로 끝까지. 서버 next_cursor 는 전체 결과의 마지막 행을 가리켜 빈 쪽이 오므로(2026-11-26 실측)
    받은 마지막 행의 'WORK_DATE|WORK_PERMIT_NO' 로 직접 만든다."""
    d = json.loads(await sess.call(tool, args))
    rows = list(d.get("rows") or [])
    seen = {r.get("WORK_PERMIT_NO") for r in rows}
    pages = 1
    while d.get("has_more") and rows and pages < max_pages:
        last = rows[-1]
        nxt = json.loads(await sess.call(tool, {**args, "cursor": f"{last.get('WORK_DATE')}|{last.get('WORK_PERMIT_NO')}"}))
        got = [r for r in (nxt.get("rows") or []) if r.get("WORK_PERMIT_NO") not in seen]
        if not got:
            break
        rows += got
        seen.update(r.get("WORK_PERMIT_NO") for r in got)
        pages += 1
        d["has_more"] = nxt.get("has_more")
    d["rows"], d["pages"] = rows, pages
    return d


async def call_all(tool: str, args: dict) -> dict:
    """she_work_permits 를 끝까지 받아 하나의 봉투로 합친다 — 여러 해는 연도별로 나눠 세션 하나에서 동시에 받는다."""
    slices = _year_slices(args.get("date_from") or "2015-11-01", args.get("date_to") or time.strftime("%Y-12-31"))
    async with Session() as sess:
        parts = await asyncio.gather(*[_fetch_slice(sess, tool, {**args, "date_from": a, "date_to": b}) for a, b in slices])
    rows, seen = [], set()
    for d in parts:
        for r in d.get("rows") or []:
            if r.get("WORK_PERMIT_NO") not in seen:
                seen.add(r.get("WORK_PERMIT_NO")); rows.append(r)
    rows.sort(key=lambda r: (r.get("WORK_DATE") or "", r.get("WORK_PERMIT_NO") or 0), reverse=True)
    out = dict(parts[0])
    out.update(rows=rows, returned=len(rows), total_matched=len(rows), has_more=any(d.get("has_more") for d in parts),
               next_cursor=None, pages=sum(d.get("pages", 1) for d in parts), slices=len(slices),
               applied_range={"from": slices[0][0], "to": slices[-1][1], "to_inclusive": True, "date_column": "WORK_DATE(작업일)"})
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    tool, args, flags = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3:]
    if "--all" in flags:
        d = asyncio.run(call_all(tool, args))
        text = json.dumps(d, ensure_ascii=False, indent=2)
    else:
        text = asyncio.run(call(tool, args))
    if "--table" in flags:
        try:
            print(permit_table(json.loads(text)))
        except ValueError:
            print(text)
    else:
        print(text)
