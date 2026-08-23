# -*- coding: utf-8 -*-
"""fill_ncr_2302b.py의 각 단계를 누적 체크포인트로 저장해서 어느 단계에서 깨지는지 찾는다."""
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_BREAK
from pathlib import Path

SRC = Path(r"D:\Cowork\library_for_stationary_equipment\New_Report\Form\NCR_○○팀_과_○○문제점_201117____장치.decrypted.docx")
OUTDIR = Path(r"D:\Cowork\U1-DA2302B_보고서\checkpoints")
OUTDIR.mkdir(exist_ok=True)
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


def checkpoint(n, name):
    doc.save(OUTDIR / f"cp{n}_{name}.docx")
    print(f"saved cp{n}_{name}")


# 1) 헤더
paras[1].runs[6].text = "동력팀 / 2단지 수처리"; clear_runs(paras[1].runs[7:])
paras[2].runs[5].text = "U1-DA2302B"
paras[3].runs[6].text = "Anion Tower-B (2B2T-B)"
paras[4].runs[4].text = "2025.11.18"; paras[4].runs[5].text = ""
r = paras[7].runs
r[1].text = "동력팀 2단지 U1-DA2302B(2B2T-B) PE Nozzle 파단 및 Rubber Lining 손상 문제점"
clear_runs(r[2:])
checkpoint(1, "header")

# 2) 개요 + Design Data
r10 = paras[10].runs
r10[2].text = ("동력팀 2단지 2B2T-B(DA2302B) Anion Tower Resin 교체 관련 개방검사 결과, "
               "PE Nozzle 파단 및 Shell 내면 Rubber Lining 손상이 발생하여 보수작업을 요청함.")
clear_runs(r10[3:])
clear_runs(paras[11].runs)
paras[14].runs[6].text = "에너지이용합리화법 "; clear_runs(paras[14].runs[7:])
paras[15].add_run("U1-DA2302B (Anion Tower-B)")
paras[16].runs[4].text = "25℃, 5㎏/㎠.g, Permeated Water Service"; clear_runs(paras[16].runs[5:])
paras[17].runs[0].text = "-재질(Shell/Head): SS400"
paras[18].runs[0].text = "-두께(Shell/Head): 14t / 18t"
paras[18].runs[1].text = "  (Capacity: ID2800×H2500㎜, 부식여유 0㎜)"
clear_runs(paras[20].runs)
checkpoint(2, "designdata")

# 3) 설비이력
history_lines = [
    '2019.08.23 : 8" Water Inlet Nozzle 내부부식 PinHole Leak 발생(부식율 71%)',
    '2019.12.04 : [OSI] Foundation 2개소 Concrete 박리·균열 확인',
    '2021.01.05 : PE Nozzle Thread 파단 → Resin 유실 발생',
]
write_multiline(paras[23].runs[3], history_lines)
clear_runs(paras[23].runs[4:])
clear_runs(paras[24].runs)
checkpoint(3, "history")

# 4) 문제점
problem_lines = [
    "□ PE Nozzle 2EA Mesh 내부 파단 발생",
    "□ Shell 내면 Rubber Lining 손상 7 Point 발생",
]
paras[28].runs[1].text = ""
write_multiline(paras[28].runs[2], problem_lines)
clear_runs(paras[28].runs[3:])
checkpoint(4, "problem")

# 5) 원인
cause_lines = ["운전 중 내부 유체 및 Resin의 유동으로 인해 파단 손상 발생한 것으로 추정.", "장시간 사용으로 인한 노후 손상 추정."]
write_multiline(paras[32].runs[3], cause_lines)
clear_runs(paras[32].runs[4:])
checkpoint(5, "cause")

# 6) 대책
paras[35].runs[3].text = "파단 발생한 PE Nozzle 2EA 신규 교체"
clear_runs(paras[35].runs[4:])
countermeasure_lines = ["□ Rubber Lining 손상 7 Point에 대한 도장보수", "□ [장기대책] Lining 재시공 또는 방식도장 요함"]
write_multiline(paras[36].runs[1], countermeasure_lines)
clear_runs(paras[36].runs[2:])
checkpoint(6, "countermeasure")

# 7) 임시조치결과
paras[38].runs[3].text = " N/A"
clear_runs(paras[38].runs[4:])
paras[39].add_run(" 임시조치 없이 즉시 완전교체 시행")
checkpoint(7, "interim")

# 8) 조치결과
paras[41].runs[3].text = " 2025.11.21 (조치완료)"
clear_runs(paras[41].runs[4:])
result_lines = [" PE Nozzle 2EA 신규 교체 완료", "Rubber Lining 손상 7 Point 도장보수 완료"]
run42 = paras[42].add_run()
write_multiline(run42, result_lines)
checkpoint(8, "result")

# 9) 사진
photos = [
    (IMG_DIR / "p12_img01.png", "Rubber Lining 손상부", "설명1"),
    (IMG_DIR / "p12_img02.png", "PE Nozzle 파단부", "설명2"),
]
photo_slots = [
    (doc.tables[0].rows[0].cells[0], doc.tables[0].rows[1].cells[0]),
    (doc.tables[0].rows[0].cells[1], doc.tables[0].rows[1].cells[1]),
]
for (img_cell, cap_cell), (img_path, name, desc) in zip(photo_slots, photos):
    p = img_cell.paragraphs[0]
    run = p.runs[0] if p.runs else p.add_run()
    run.add_picture(str(img_path), width=Inches(2.4))
    p_name, p_desc = cap_cell.paragraphs[0], cap_cell.paragraphs[1]
    p_name.runs[0].text = f"□명칭: {name}"; clear_runs(p_name.runs[1:])
    p_desc.runs[0].text = f"□내용: {desc}"; clear_runs(p_desc.runs[1:])
checkpoint(9, "photos")

print("all checkpoints saved")
