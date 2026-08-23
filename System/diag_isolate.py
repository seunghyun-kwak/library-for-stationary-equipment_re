# -*- coding: utf-8 -*-
"""어떤 조작이 파일을 깨뜨리는지 하나씩 분리해서 테스트"""
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_BREAK
from pathlib import Path

SRC = Path(r"D:\Cowork\library_for_stationary_equipment\New_Report\Form\NCR_○○팀_과_○○문제점_201117____장치.decrypted.docx")
OUTDIR = Path(r"D:\Cowork\U1-DA2302B_보고서")
IMG_DIR = Path(r"D:\Cowork\library_for_stationary_equipment\Back_Data\ECMS\ecms_images")


def write_multiline(run, lines):
    run.text = lines[0]
    for line in lines[1:]:
        run.add_break(WD_BREAK.LINE)
        run._r.add_t(line)


def clear_runs(runs):
    for r in runs:
        r.text = ""


# ── Test A: 단순 텍스트 치환만 (clear_runs + 단순 run.text 대입) ──
doc = Document(SRC)
paras = doc.paragraphs
paras[1].runs[6].text = "동력팀 / 2단지 수처리"; clear_runs(paras[1].runs[7:])
paras[2].runs[5].text = "U1-DA2302B"
paras[3].runs[6].text = "Anion Tower-B (2B2T-B)"
doc.save(OUTDIR / "test_A_simple_text.docx")

# ── Test B: write_multiline (add_break + _r.add_t) 사용 ──
doc = Document(SRC)
paras = doc.paragraphs
write_multiline(paras[28].runs[2], ["줄1 테스트", "줄2 테스트", "줄3 테스트"])
clear_runs(paras[28].runs[3:])
doc.save(OUTDIR / "test_B_multiline_break.docx")

# ── Test C: 표 셀에 사진 삽입 ──
doc = Document(SRC)
p = doc.tables[0].rows[0].cells[0].paragraphs[0]
run = p.runs[0] if p.runs else p.add_run()
run.add_picture(str(IMG_DIR / "p12_img01.png"), width=Inches(2.4))
doc.save(OUTDIR / "test_C_picture_in_table.docx")

print("saved A, B, C")
