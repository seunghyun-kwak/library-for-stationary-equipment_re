# -*- coding: utf-8 -*-
"""사진+캡션 조합 중 어떤 게 문제인지 분리 테스트 (매번 깨끗한 원본 템플릿에서 시작)"""
from docx import Document
from docx.shared import Inches
from pathlib import Path

SRC = Path(r"D:\Cowork\library_for_stationary_equipment\New_Report\Form\NCR_○○팀_과_○○문제점_201117____장치.decrypted.docx")
OUTDIR = Path(r"D:\Cowork\U1-DA2302B_보고서\checkpoints")
IMG_DIR = Path(r"D:\Cowork\library_for_stationary_equipment\Back_Data\ECMS\ecms_images")


def clear_runs(runs):
    for r in runs:
        r.text = ""


def set_caption(cell, name, desc):
    p_name, p_desc = cell.paragraphs[0], cell.paragraphs[1]
    p_name.runs[0].text = f"□명칭: {name}"; clear_runs(p_name.runs[1:])
    p_desc.runs[0].text = f"□내용: {desc}"; clear_runs(p_desc.runs[1:])


# test D: 사진 1장 + 그 캡션만 편집 (같은 셀 쌍)
doc = Document(SRC)
t0 = doc.tables[0]
p = t0.rows[0].cells[0].paragraphs[0]
run = p.runs[0] if p.runs else p.add_run()
run.add_picture(str(IMG_DIR / "p12_img01.png"), width=Inches(2.4))
set_caption(t0.rows[1].cells[0], "테스트명칭", "테스트내용")
doc.save(OUTDIR / "test_D_1photo_1caption.docx")

# test E: 사진 2장 (양쪽 셀), 캡션 편집 없음
doc = Document(SRC)
t0 = doc.tables[0]
for ci, img in enumerate(["p12_img01.png", "p12_img02.png"]):
    p = t0.rows[0].cells[ci].paragraphs[0]
    run = p.runs[0] if p.runs else p.add_run()
    run.add_picture(str(IMG_DIR / img), width=Inches(2.4))
doc.save(OUTDIR / "test_E_2photos_nocaption.docx")

# test F: 캡션 2개만 편집, 사진 없음
doc = Document(SRC)
t0 = doc.tables[0]
set_caption(t0.rows[1].cells[0], "테스트명칭1", "테스트내용1")
set_caption(t0.rows[1].cells[1], "테스트명칭2", "테스트내용2")
doc.save(OUTDIR / "test_F_2captions_nophoto.docx")

# test G: 사진 2장 + 캡션 2개 (cp9와 동일 조합이지만 깨끗한 원본에서 시작 - 누적편집 없음)
doc = Document(SRC)
t0 = doc.tables[0]
photos = [("p12_img01.png", "명칭1", "내용1"), ("p12_img02.png", "명칭2", "내용2")]
for ci, (img, name, desc) in enumerate(photos):
    p = t0.rows[0].cells[ci].paragraphs[0]
    run = p.runs[0] if p.runs else p.add_run()
    run.add_picture(str(IMG_DIR / img), width=Inches(2.4))
    set_caption(t0.rows[1].cells[ci], name, desc)
doc.save(OUTDIR / "test_G_2photos_2captions_fresh.docx")

print("saved D, E, F, G")
