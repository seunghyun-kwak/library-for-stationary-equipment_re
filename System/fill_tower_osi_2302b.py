# -*- coding: utf-8 -*-
"""U1-DA2302B Tower OSI Check Sheet 초안 작성
Back_Data(ECMS/NCR/MAPS) 및 New_Report의 기존 NCR 초안 내용을 근거로
New_Report/Form/011 SHEET - Tower.decrypted.docx 를 채워 초안을 만든다.
"""
from docx import Document
from docx.shared import Inches
from pathlib import Path

SRC = Path(r"D:\Cowork\library_for_stationary_equipment\New_Report\Form\011 SHEET - Tower.decrypted.docx")
OUT = Path(r"D:\Cowork\library_for_stationary_equipment\New_Report\[OSI CHECK SHEET] U1-DA2302B (Tower)_251118_draft.docx")
IMG_DIR = Path(r"D:\Cowork\library_for_stationary_equipment\Back_Data\ECMS\ecms_images")

doc = Document(SRC)


def set_para_value(para, value):
    """첫 run 서식 유지, 마지막 run에 값 채우기 (라벨/콜론 run은 그대로 둠)"""
    runs = para.runs
    runs[-1].text = value


def set_cell_result(cell, value):
    p = cell.paragraphs[0]
    if not p.runs:
        p.add_run(value)
        return
    p.runs[0].text = value
    for r in p.runs[1:]:
        r.text = ""


# 1) 헤더
set_para_value(doc.paragraphs[3], "동력팀 / 2단지 수처리")          # PLANT
set_para_value(doc.paragraphs[4], "2025.11.18")                     # DATE
set_para_value(doc.paragraphs[5], "")                                # INSPECTOR (미정 - 공란 유지)
set_para_value(doc.paragraphs[6], "U1-DA2302B (Anion Tower-B, 2B2T-B)")  # ITEM NO.(NAME)

# 2) 점검결과 테이블 (Table 0) - 과거 OSI 이력상 미조치 항목만 갱신, 나머지는 기존 "양호 이상" 유지
t0 = doc.tables[0]
set_cell_result(t0.rows[1].cells[5],
    "이상있음 (Handrail Mid-bar Cutting - 2019.12.04 발견, 2023.12.15 재확인, 미조치 지속)")   # Platform
set_cell_result(t0.rows[7].cells[5],
    "이상있음 (Foundation Concrete 박리·균열 - 2019.12.04 발견, 2023.12.15 재확인, 미조치 지속)")  # Foundation 균열,파손 (1)
set_cell_result(t0.rows[9].cells[5],
    "이상있음 (상동)")  # Foundation 균열,파손 (2, 중복행)

# 3) 상세사항 (자유 기술) - row15 cell1의 빈 문단들에 채움
detail_lines = [
    "[2025.11.18 개방검사 결과 - Resin 교체 목적 개방검사]",
    "· PE Nozzle 2EA(동쪽 남측#1, 북측#1) Mesh 내부 파단 확인",
    "· Shell 내면 Rubber Lining 손상 7개소 확인",
    "   - Mechanical Damage 1개소(길이 500mm), Sight Glass 하단 Lining 터짐 1개소, 국부 부풀음/터짐 5개소",
    "· Top Head 내면 8\" Water Inlet Nozzle 주변 부식 Scale 및 Rubber Lining 균열 확인",
    "",
    "[조치사항 - 2025.11.21 완료, NCR 발행]",
    "· PE Nozzle 2EA 신규 교체, Rubber Lining 손상 7개소 도장보수 완료",
    "· [장기대책] 부식 및 Rubber Lining 균열 관련 Lining 재시공 또는 방식도장 계획 수립 필요",
    "",
    "[전회(2023.12.15) OSI 미조치 사항 - 금회 재확인, 지속 미조치]",
    "· Foundation Concrete 박리·균열",
    "· Platform Handrail Mid-bar Cutting",
]
detail_cell = t0.rows[15].cells[1]
empty_paras = detail_cell.paragraphs
for i, line in enumerate(detail_lines):
    if i < len(empty_paras):
        p = empty_paras[i]
        if p.runs:
            p.runs[0].text = line
        else:
            p.add_run(line)
    else:
        detail_cell.add_paragraph(line)

# 4) 사진 테이블 (Table 1) - 실제 ECMS 원본 사진(2025.11.18/21) 삽입
t1 = doc.tables[1]
photo_cells = [t1.rows[0].cells[0], t1.rows[0].cells[1]]
caption_cells = [t1.rows[1].cells[0], t1.rows[1].cells[1]]

photos = [
    (IMG_DIR / "p12_img01.png", "Rubber Lining 손상부", "Shell 내면 Rubber Lining 손상 발생 현황 (2025.11.18)"),
    (IMG_DIR / "p12_img02.png", "PE Nozzle 파단부",     "PE Nozzle Mesh 내부 파단 발생 (2025.11.21)"),
]

for cell, (img_path, name, desc) in zip(photo_cells, photos):
    p = cell.paragraphs[0]
    run = p.runs[0] if p.runs else p.add_run()
    run.add_picture(str(img_path), width=Inches(2.6))

for cell, (_, name, desc) in zip(caption_cells, photos):
    p_name, p_desc = cell.paragraphs[0], cell.paragraphs[1]
    p_name.runs[0].text = f"● 명칭: {name}"
    p_desc.runs[0].text = f"● 내용: {desc}"

doc.save(OUT)
print("saved:", OUT)
