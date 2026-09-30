"""설비번호를 못 붙인 미결 NCR 을 사람이 검토할 수 있게 엑셀로 뽑는다.

이 건들은 제목에도 본문 대상설비란에도 설비태그가 없어 **교차검증 자체가 안 된다.**
그래서 전부 '미결' 로 떨어지는데, 그건 방치됐다는 뜻이 아니라 **모른다**는 뜻이다.
기계가 더 할 수 있는 게 없으므로 사람이 보게 넘긴다.

검토를 돕기 위해 붙인 것
  · 공장      제목·본문에서 읽었다. 담당별로 나눠 보라고.
  · 대상설비   본문 Item No./Line No. — 배관은 설비태그가 아니라 배관번호가 신원이다.
  · 문제점·원인·대책  NCR 본문 원문. 이것만 봐도 대개 판단이 선다.
  · 확인·조치필요 빈 칸. 검토하며 채우라고 비워 뒀다.
  · 원본폴더   첨부가 든 공유폴더 경로. 붙여넣으면 바로 열린다.

정렬은 공장 → 최근순. 한 공장씩 훑는 게 실제 일하는 순서라서다.

사용:
    py -3.12 webapp\\ncr\\export_untagged.py [출력경로.xlsx]
"""
import os
import re
import sys
from collections import Counter
from datetime import date

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # webapp
sys.path.insert(0, HERE)
import ncr_open as N        # noqa: E402

DEFAULT_OUT = os.path.join(HERE, "exports", "미결NCR_설비미상.xlsx")

COLS = [
    ("순번", 6), ("공장", 10), ("최초제기일", 12), ("경과년", 8), ("상태", 9),
    ("손상유형", 11), ("담당", 9), ("NCR번호", 13),
    ("제목", 52), ("대상설비(본문)", 26),
    ("문제점", 60), ("원인", 46), ("대책", 52),
    ("확인", 8), ("조치필요", 10), ("메모", 22),
    ("원본폴더", 44),
]

# 엑셀은 XML 이라 제어문자를 못 담는다. Word 표에서 뽑은 글에 \x07(셀 끝) 같은 게 섞여 있다.
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _x(v):
    return _CTRL.sub(" ", v) if isinstance(v, str) else v


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    os.makedirs(os.path.dirname(out), exist_ok=True)

    rows, stat = N.scan_cached()
    un = [r for r in rows if not r["tags"]]
    # 공장별로 묶고 그 안에서 최근순. 한 공장씩 훑는 게 실제 일하는 순서다.
    # 공장을 못 읽은 건은 맨 뒤로 보낸다.
    ordered = sorted(un, key=lambda r: (r["plant"] == "", r["plant"],
                                        [-ord(c) for c in r["date"]]))

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "설비미상 미결NCR"

    head_fill = PatternFill("solid", fgColor="E8521A")
    head_font = Font(color="FFFFFF", bold=True, size=10)
    thin = Side(style="thin", color="D8DCE4")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    input_fill = PatternFill("solid", fgColor="FFF8E1")     # 사람이 채울 칸

    ws.append([c[0] for c in COLS])
    for i, (_, w) in enumerate(COLS, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
        c = ws.cell(1, i)
        c.fill, c.font, c.border = head_fill, head_font, border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 22

    for n, r in enumerate(ordered, 1):
        ws.append([_x(v) for v in [
            n, r["plant"] or "", r["date"], r["age_years"], r["status"],
            r["damage"], r["owner"], r["ncr_no"],
            r["title"], r["item_no"],
            r["issue"], r["cause"], r["plan"],
            "", "", "",
            os.path.join(N.BASE, "mydrive_NCR", r["source_path"]) if r["source_path"] else "",
        ]])

    last = ws.max_row
    for row in ws.iter_rows(min_row=2, max_row=last, max_col=len(COLS)):
        for c in row:
            c.border = border
            c.alignment = Alignment(vertical="top", wrap_text=c.column in (9, 10, 11, 12, 13))
        for col in (14, 15, 16):                   # 확인·조치필요·메모
            row[col - 1].fill = input_fill
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(COLS)), last)

    # 두 번째 시트에 이게 무엇이고 왜 여기 있는지 적어 둔다
    info = wb.create_sheet("읽는 법")
    for line in [
        ["설비번호를 못 붙인 미결 NCR — %d건" % len(ordered)],
        ["뽑은 날", date.today().isoformat()],
        [],
        ["이 목록이 무엇인가"],
        ["NCR 아카이브 문서 %d건을 제목 기준으로 묶어 %d건으로 만들고," % (stat["documents"], stat["cases"])],
        ["'[조치완료]' 판본이 따로 있는 %d건을 걷어내 미결 %d건을 남겼다."
         % (stat["closed_elsewhere"] + stat["closed_similar"], stat["open_cases"])],
        ["그 미결을 고정기계 검사이력·eCMS·후속 NCR 과 대조해 재발/서류미비 등으로 갈랐는데,"],
        ["여기 있는 %d건은 **제목에도 본문에도 설비번호가 없어 대조 자체를 못 한 건**이다." % len(ordered)],
        [],
        ["중요"],
        ["'미결' 로 적혀 있지만 방치됐다는 뜻이 아니다. 조치됐는지 아닌지 **모른다**는 뜻이다."],
        ["실제로 조치가 끝났는데 NCR 제목만 안 고친 건도 섞여 있을 것이다."],
        [],
        ["왜 설비번호가 없나"],
        ["· 배관 NCR — 배관은 설비태그가 아니라 배관번호가 신원이다 ('3\"MS8001-BA3-H')."],
        ["  본문에서 읽은 것은 '대상설비(본문)' 칸에 넣었다."],
        ["· 위치로만 적은 건 — '동력팀 1단지 6\"오수배관', 'NCC C1C2 Area' 처럼."],
        ["· 벨로우즈·밸브 등 eCMS 설비목록에 없는 품목."],
        [],
        ["채워 주실 칸 (노란색)"],
        ["확인      — 보셨으면 O"],
        ["조치필요   — 아직 살아 있는 건이면 O"],
        ["메모      — 설비번호를 아시면 적어 주세요. 그러면 다음 검출부터 자동 대조됩니다."],
        [],
        ["원본 보기"],
        ["'원본폴더' 경로를 탐색기 주소창에 붙여넣으면 NCR 첨부(.mht, .docx)가 그대로 있습니다."],
    ]:
        info.append(line)
    info.column_dimensions["A"].width = 96
    info.cell(1, 1).font = Font(bold=True, size=13)
    for r in (4, 10, 14, 20, 25):
        info.cell(r, 1).font = Font(bold=True, color="E8521A")

    wb.save(out)
    print("%d건 → %s" % (len(ordered), out))
    for k, v in sorted(Counter(r["plant"] or "(미상)" for r in ordered).items(),
                       key=lambda x: -x[1]):
        print("   %-10s %3d" % (k, v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
