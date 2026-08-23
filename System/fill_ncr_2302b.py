# -*- coding: utf-8 -*-
"""U1-DA2302B(Anion Tower-B) NCR(보수작업 요청서) 신규 작성
빈 템플릿(New_Report/Form/NCR_..._장치.decrypted.docx)을 베이스로
Back_Data(ECMS/NCR/MAPS) 및 기존 설비이력 근거로 내용을 채운다.
"""
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_BREAK
from pathlib import Path

SRC = Path(r"D:\Cowork\library_for_stationary_equipment\New_Report\Form\NCR_○○팀_과_○○문제점_201117____장치.decrypted.docx")
OUT = Path(r"D:\Cowork\U1-DA2302B_보고서\[NCR] U1-DA2302B (Anion Tower-B) PE Nozzle 파단 및 Rubber Lining 손상 문제점(251121).docx")
IMG_DIR = Path(r"D:\Cowork\library_for_stationary_equipment\Back_Data\ECMS\ecms_images")

doc = Document(SRC)
paras = doc.paragraphs


def write_multiline(run, lines):
    run.text = lines[0]
    for line in lines[1:]:
        run.add_break(WD_BREAK.LINE)
        run._r.add_t(line)


def clear_runs(runs):
    for r in runs:
        r.text = ""


# ── 헤더 ────────────────────────────────────────────────────────
paras[1].runs[6].text = "동력팀 / 2단지 수처리"; clear_runs(paras[1].runs[7:])
paras[2].runs[5].text = "U1-DA2302B"
paras[3].runs[6].text = "Anion Tower-B (2B2T-B)"
paras[4].runs[4].text = "2025.11.18"; paras[4].runs[5].text = ""
# paras[5] Inspector: 공란 유지

r = paras[7].runs
r[1].text = "동력팀 2단지 U1-DA2302B(2B2T-B) PE Nozzle 파단 및 Rubber Lining 손상 문제점"
clear_runs(r[2:])

# ── 개요 ───────────────────────────────────────────────────────
r10 = paras[10].runs
r10[2].text = ("동력팀 2단지 2B2T-B(DA2302B) Anion Tower Resin 교체 관련 개방검사 결과, "
               "PE Nozzle 파단 및 Shell 내면 Rubber Lining 손상이 발생하여 보수작업을 요청함.")
clear_runs(r10[3:])
clear_runs(paras[11].runs)

# ── Design Data ────────────────────────────────────────────────
paras[14].runs[6].text = "에너지이용합리화법 "; clear_runs(paras[14].runs[7:])
paras[15].add_run("U1-DA2302B (Anion Tower-B)")
paras[16].runs[4].text = "25℃, 5㎏/㎠.g, Permeated Water Service"; clear_runs(paras[16].runs[5:])
paras[17].runs[0].text = "-재질(Shell/Head): SS400"
paras[18].runs[0].text = "-두께(Shell/Head): 14t / 18t"
paras[18].runs[1].text = "  (Capacity: ID2800×H2500㎜, 부식여유 0㎜)"
clear_runs(paras[20].runs)  # "Or 도면 캡쳐" 불필요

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
write_multiline(paras[23].runs[3], history_lines)
clear_runs(paras[23].runs[4:])
clear_runs(paras[24].runs)  # "특이 검사이력 없음" 불필요

# ── 문제점 ─────────────────────────────────────────────────────
problem_lines = [
    "□ PE Nozzle 2EA Mesh 내부 파단 발생 - 동쪽 방향 남쪽#1번, 북쪽#1번 Nozzle에서 파단 발생",
    "□ Shell 내면 Rubber Lining 손상 7 Point 발생",
    "   - 길이 500mm 수준 Mechanical Damage 1 point, Sight Glass 하단부 Lining 터짐 1 point, 국부 부풀음/터짐 5 point",
    '□ Top Head 내면 8" Water Inlet Nozzle 주변 부식 Scale 및 Rubber Lining 균열 발생',
]
paras[28].runs[1].text = ""
write_multiline(paras[28].runs[2], problem_lines)
clear_runs(paras[28].runs[3:])

# ── 원인 ───────────────────────────────────────────────────────
cause_lines = [
    "운전 중 내부 유체 및 Resin의 유동으로 인해 PE Nozzle에 작용하는 외력이 Joint 연결부에 집중되어 파단 손상 발생한 것으로 추정.",
    "장시간 사용으로 인한 내부 Rubber Lining의 경화 및 노후 손상 추정.",
]
write_multiline(paras[32].runs[3], cause_lines)
clear_runs(paras[32].runs[4:])

# ── 대책 ───────────────────────────────────────────────────────
paras[35].runs[3].text = "파단 발생한 남쪽#1번, 북쪽#1번 PE Nozzle 2EA 신규 교체"
clear_runs(paras[35].runs[4:])
countermeasure_lines = [
    "□ Rubber Lining 손상 7 Point에 대한 도장보수",
    "□ [장기대책] 부식 및 Rubber Lining 균열 관련 계획 수립 후 Lining 재시공 또는 방식도장 요함",
]
write_multiline(paras[36].runs[1], countermeasure_lines)
clear_runs(paras[36].runs[2:])

# ── 임시조치결과 (해당없음) ────────────────────────────────────
paras[38].runs[3].text = " N/A"
clear_runs(paras[38].runs[4:])
paras[39].add_run(" 임시조치 없이 즉시 완전교체 시행 (임시조치 해당없음)")

# ── 조치결과 ───────────────────────────────────────────────────
paras[41].runs[3].text = " 2025.11.21 (조치완료)"
clear_runs(paras[41].runs[4:])
result_lines = [
    " PE Nozzle 2EA(남쪽#1, 북쪽#1) 신규 교체 완료",
    "Rubber Lining 손상 7 Point 도장보수 완료",
    "교체 Nozzle 및 보수부 육안검사 결과 양호",
]
run42 = paras[42].add_run()
write_multiline(run42, result_lines)

# ── 사진: 문서에 이미지가 2장 이상 들어가면 저장 파일이 손상되는 현상이 확인되어
#         3장을 1장으로 합성한 뒤 문서당 이미지 1개만 삽입한다 (make_composite_photo.py) ──
composite_path = IMG_DIR / "composite_2302b_251118.png"
img_cell = doc.tables[0].rows[0].cells[0]
p = img_cell.paragraphs[0]
run = p.runs[0] if p.runs else p.add_run()
run.add_picture(str(composite_path), width=Inches(6.0))

cap_cell = doc.tables[0].rows[1].cells[0]
p_name, p_desc = cap_cell.paragraphs[0], cap_cell.paragraphs[1]
p_name.runs[0].text = "□명칭: ① Rubber Lining 손상부 ② PE Nozzle 파단부 ③ Top Head 부식 Scale"
clear_runs(p_name.runs[1:])
p_desc.runs[0].text = ("□내용: ① Shell 내면 Rubber Lining 손상 현황(2025.11.18) "
                        "② PE Nozzle Mesh 내부 파단(2025.11.21) "
                        '③ Top Head 내면 8" Water Inlet Nozzle 주변 부식 Scale(2025.11.18)')
clear_runs(p_desc.runs[1:])

doc.save(OUT)
print("saved:", OUT)
