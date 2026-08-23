# -*- coding: utf-8 -*-
"""U1-DA2302B(Anion Tower-B) 개방검사 보고서(기타양식) 신규 작성
공통_검사보고서_양식.decrypted.docx(Heat Exchanger 기준)을 베이스로 하되,
Tube내/외면 등 열교환기 전용 항목을 Tower(Shell/Nozzle/Platform/Foundation 등)에 맞게 손질한다.
"""
from docx import Document
from docx.shared import Inches
from pathlib import Path

SRC = Path(r"D:\Cowork\library_for_stationary_equipment\New_Report\Form\공통_검사보고서_양식.decrypted.docx")
OUT = Path(r"D:\Cowork\U1-DA2302B_보고서\[개방검사 보고서] U1-DA2302B (Anion Tower-B)_251118.docx")
IMG_DIR = Path(r"D:\Cowork\library_for_stationary_equipment\Back_Data\ECMS\ecms_images")

doc = Document(SRC)
paras = doc.paragraphs


def clear_runs(runs):
    for r in runs:
        r.text = ""


def set_caption(cell, name, desc):
    p_name, p_desc = cell.paragraphs[0], cell.paragraphs[1]
    p_name.runs[0].text = f"□명칭: {name}"; clear_runs(p_name.runs[1:])
    p_desc.runs[0].text = f"□내용: {desc}"; clear_runs(p_desc.runs[1:])


# ── 헤더 ────────────────────────────────────────────────────────
paras[1].runs[6].text = "동력팀 / 2단지 수처리"; clear_runs(paras[1].runs[7:])
paras[2].runs[9].text = "U1-DA2302B"; clear_runs(paras[2].runs[10:])
paras[3].runs[6].text = "Anion Tower-B (2B2T-B)"
paras[4].runs[3].text = "2025.11.18"; paras[4].runs[4].text = ""
# paras[5] Inspector: 공란 유지

paras[7].runs[1].text = "U1-DA2302B(Anion Tower-B) Resin교체 개방검사 보고서"
paras[7].runs[2].text = ""

paras[10].add_run(
    "동력팀 2단지 U1-DA2302B(2B2T-B) Anion Tower Resin 교체를 위한 정기 개방검사 실시 중 "
    "PE Nozzle 파단 및 Rubber Lining 손상이 확인되어 NCR 발행 후 보수 완료함."
)

# ── Design Data ────────────────────────────────────────────────
paras[13].runs[6].text = "에너지이용합리화법 "; clear_runs(paras[13].runs[7:])
paras[14].add_run("U1-DA2302B (Anion Tower-B)")
paras[15].runs[4].text = "25℃, 5㎏/㎠.g, Permeated Water Service"; clear_runs(paras[15].runs[5:])
paras[16].runs[0].text = "-재질(Shell/Head): SS400"
paras[17].runs[0].text = "-두께(Shell/Head): 14t / 18t"
paras[17].runs[1].text = "  (Capacity: ID2800×H2500㎜, 부식여유 0㎜)"
clear_runs(paras[19].runs)  # "Or 도면 캡쳐" 불필요

# ── 설비이력 ───────────────────────────────────────────────────
history_lines = [
    '2019.08.23 : 8" Water Inlet Nozzle 내부부식 PinHole Leak 발생(부식율 71%) → 2019.08.24 Nozzle Neck+Flange 신규교체, 방식도장 완료',
    '2019.12.04 : [OSI] Foundation 2개소 Concrete 박리·균열, Platform Handrail Mid-bar Cutting 확인',
    '2021.01.05 : PE Nozzle Thread 파단 → Resin 유실 발생 → 2021.01.06 PE Nozzle 신규교체',
    '2021.01.11 : 8" Water Inlet Nozzle 용접부 관통 2개소(두께감소율 72%) → 2021.01.13/14 Nozzle 신규교체+방식도장 완료',
    '2022.07.14 : PE Nozzle 1EA 탈락, Top Head 내면 Pitting Corrosion 심함(잔존두께 3.8mm, 감소율 79%)',
    '2022.07.18 : Top Head/Shell 상부 1300mm 구간 Pitting Corrosion, 부식깊이 Max. 13.22mm',
    '2022.08.02 : 8" Inlet Nozzle Neck 전둘레 Jacketing 보수, 비파괴검사(MT) 양호',
    '2022.08.03 : Top Head/Shell 상부 육성용접(31 Point) 및 도장보수 완료',
    '2022.08.04 : PE Nozzle 1EA 신규교체, 전체 PE Nozzle 끝단 Rubber Sheet 보강 완료',
    '2023.12.15 : [OSI] Foundation Concrete 박리·균열, Handrail Mid-bar Cutting 지속 미조치 확인',
]
from docx.enum.text import WD_BREAK


def write_multiline(run, lines):
    run.text = lines[0]
    for line in lines[1:]:
        run.add_break(WD_BREAK.LINE)
        run._r.add_t(line)


write_multiline(paras[22].runs[3], history_lines)
clear_runs(paras[22].runs[4:])
clear_runs(paras[23].runs)  # "특이 검사이력 없음" 불필요

# ── TABLE0: 부품명/구분 - 검사결과 요약 (Tower에 맞게 라벨/내용 조정) ──
t0 = doc.tables[0]
t0.rows[1].cells[0].paragraphs[0].runs[0].text = "Shell 내면(Rubber Lining)"
t0.rows[1].cells[1].paragraphs[0].add_run(
    "손상 7개소 확인(Mechanical Damage 1, Sight Glass 하단 터짐 1, 국부 부풀음/터짐 5) → 도장보수 완료(2025.11.21)")
t0.rows[2].cells[0].paragraphs[0].runs[0].text = "Nozzle(PE Nozzle/Distributor)"
t0.rows[2].cells[1].paragraphs[0].add_run(
    "Mesh 내부 파단 2EA(남측#1, 북측#1) → 신규 교체 완료(2025.11.21)")
t0.rows[3].cells[1].paragraphs[0].add_run(
    "Top Head 내면 8\" Water Inlet Nozzle 주변 부식 Scale 및 Rubber Lining 균열 확인")
t0.rows[4].cells[0].paragraphs[0].runs[0].text = "NDE(PT 등)"
t0.rows[4].cells[1].paragraphs[0].add_run("해당없음 (금회 육안검사 및 교체 위주 시행, 별도 NDE 미실시)")
t0.rows[5].cells[1].paragraphs[0].add_run("Rubber Lining 손상부 재시공 또는 방식도장 계획 수립 필요(장기대책)")
t0.rows[6].cells[1].paragraphs[0].add_run("NCR 발행 - PE Nozzle 파단 및 Rubber Lining 손상 문제점 (2025.11.21 조치완료)")
t0.rows[7].cells[1].paragraphs[0].add_run("Foundation Concrete 박리·균열, Platform Handrail Mid-bar Cutting 미조치건 반영 요")

# ── 1. 육안검사 결과 ─────────────────────────────────────────────
paras[27].runs[2].text = " 내부 상태 (Resin 교체 개방검사)"
paras[28].runs[1].text = "Shell 내면(Rubber Lining): 손상 7개소 확인"
paras[29].runs[0].text = ("  - Mechanical Damage 1개소(길이 500mm), Sight Glass 하단부 Lining 터짐 1개소, "
                           "국부 부풀음/터짐 5개소")
clear_runs(paras[29].runs[1:])
paras[30].runs[0].text = "  - 2025.11.21 도장보수 완료"
clear_runs(paras[30].runs[1:])
clear_runs(paras[31].runs)

paras[33].runs[1].text = "Nozzle/Distributor(PE Nozzle, Mesh): 2EA Mesh 내부 파단 확인"
paras[34].runs[0].text = "  - 동쪽 방향 남쪽#1번, 북쪽#1번 Nozzle에서 파단 발생"
clear_runs(paras[34].runs[1:])
paras[35].runs[0].text = "  - 2025.11.21 PE Nozzle 2EA 신규 교체 완료"
clear_runs(paras[35].runs[1:])

# ── 사진: 문서에 이미지가 2장 이상 들어가면 저장 파일이 손상되는 현상이 확인되어
#         3장을 1장으로 합성한 뒤 문서당 이미지 1개만 삽입한다 (make_composite_photo.py) ──
t1 = doc.tables[1]
composite_path = IMG_DIR / "composite_2302b_251118.png"
p = t1.rows[0].cells[0].paragraphs[0]
run = p.runs[0] if p.runs else p.add_run()
run.add_picture(str(composite_path), width=Inches(6.0))
set_caption(
    t1.rows[1].cells[0],
    "① Rubber Lining 손상부 ② PE Nozzle 파단부 ③ Top Head 부식 Scale",
    "① Shell 내면 Rubber Lining 손상 현황(2025.11.18) ② PE Nozzle Mesh 내부 파단(2025.11.21) "
    '③ Top Head 내면 8" Water Inlet Nozzle 주변 부식 Scale(2025.11.18)',
)

# ── 2) Top Head 및 외부 상태 ─────────────────────────────────────
paras[38].runs[3].text = "Top Head 및 외부 상태"; clear_runs(paras[38].runs[4:])
paras[39].runs[0].text = ('  □ Top Head 내면(부식/Scale/Lining균열): 8" Water Inlet Nozzle 주변 '
                          '부식 Scale 및 Rubber Lining 균열 확인')
clear_runs(paras[39].runs[1:])
paras[40].runs[0].text = "  □ Shell 외면(도장,보온): 특이사항 없음(양호)"
clear_runs(paras[40].runs[1:])
paras[41].runs[0].text = "  □ Nozzle Flange/용접부: 특이사항 없음(양호)"
paras[42].runs[1].text = "Platform/Ladder"
paras[42].runs[2].text = ": Handrail Mid-bar Cutting 미조치 지속(2019.12.04 발견, 2023.12.15 재확인)"
paras[43].runs[0].text = "  □ Foundation: Concrete 박리·균열 미조치 지속(2019.12.04 발견, 2023.12.15 재확인)"
paras[44].runs[0].text = "  □ Support/Earth Lug: 특이사항 없음(양호)"
paras[45].runs[0].text = "  □ Piping(연결배관): 특이사항 없음(양호)"
clear_runs(paras[45].runs[1:])

# Table2는 이미지 없이 비워둠 (문서당 이미지 1개만 삽입 - 위 composite 참조)

# ── 3) 기타 / 5) External 상태 ───────────────────────────────────
paras[48].runs[2].text = "Manhole 개폐 및 Gasket 상태"
paras[48].runs[3].text = ""
paras[48].runs[4].text = ": 양호"
paras[49].runs[0].text = "□ 기타 구조물 특이사항"
clear_runs(paras[49].runs[1:4])
paras[49].runs[4].text = ": 없음"
paras[54].runs[2].text = ": 특이사항 없음(양호)"
paras[55].runs[4].text = " 상태: 양호"
paras[56].runs[1].text = "기타 구조물 특이사항: 없음"

# ── 2. 특수검사 결과(IRIS/ECT) - Tower엔 해당없음 ────────────────
paras[59].runs[2].text = " 해당없음 (Tower 설비로 Tube Bundle 없음 - IRIS/ECT 대상 아님)"
t3 = doc.tables[3]
t3.rows[1].cells[0].paragraphs[0].runs[0].text = "해당없음"
t3.rows[1].cells[1].paragraphs[0].runs[0].text = "-"
t3.rows[1].cells[2].paragraphs[0].runs[0].text = "-"
t3.rows[1].cells[3].paragraphs[0].runs[0].text = "-"
t3.rows[1].cells[4].paragraphs[0].add_run("-")

# ── 3. 비파괴검사(NDE) 결과 ──────────────────────────────────────
paras[62].runs[4].text = " 및 방법: 해당없음 (금회 별도 NDE 미실시)"
paras[63].runs[2].text = " 검사결과: -"

# ── 4. 초음파 두께측정결과 ───────────────────────────────────────
paras[66].runs[3].text = ("검사결과: 금회 정기 두께측정 미실시. (과거이력) 2021.01 8\" Water Inlet Nozzle Neck "
                           "두께감소율 72%(공칭8.18t→최소2.32mm), 2022.07 Top Head/Shell Pitting깊이 Max 13.22mm")
t4 = doc.tables[4]
t4.rows[1].cells[1].paragraphs[0].runs[0].text = "14"
for c in range(2, 6):
    t4.rows[1].cells[c].paragraphs[0].runs[0].text = "미실시"
t4.rows[2].cells[0].paragraphs[0].runs[0].text = "Head"
t4.rows[2].cells[1].paragraphs[0].runs[0].text = "18"
for c in range(2, 6):
    t4.rows[2].cells[c].paragraphs[0].runs[0].text = "미실시"
# "Shell Cover" 행 삭제 (Tower는 Shell/Head 2 Part만 존재, Heat Exchanger 전용 Part 제거)
t4._tbl.remove(t4.rows[3]._tr)

# ── 5~7. 계획작업/보수작업(NCR)/검사의견 ────────────────────────
paras[71].add_run(" Rubber Lining 손상부 재시공 또는 방식도장 계획 수립 필요(장기대책)")
paras[72].add_run("차기 개방검사 시 Foundation/Platform 미조치건 함께 시공 검토")

paras[75].add_run(" NCR 발행: 동력팀 2단지 U1-DA2302B(2B2T-B) PE Nozzle 파단 및 Rubber Lining 손상 문제점")
paras[76].add_run(" 조치완료(2025.11.21): PE Nozzle 2EA 신규교체, Rubber Lining 7개소 도장보수")

paras[79].add_run(" Foundation Concrete 박리·균열, Platform Handrail Mid-bar Cutting - 수년째 미조치 상태로 "
                   "차기 정수 시 반드시 조치 요망")
paras[80].add_run(" Rubber Lining 노후화 진행 중으로 판단되며 전면 재시공 여부 장기 계획 수립 검토 필요")

doc.save(OUT)
print("saved:", OUT)
