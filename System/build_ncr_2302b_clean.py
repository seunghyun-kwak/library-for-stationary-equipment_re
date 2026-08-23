# -*- coding: utf-8 -*-
"""U1-DA2302B(Anion Tower-B) NCR 보고서 - 처음부터 새로 만드는 클린 docx.
(기존 사내 양식 파일을 편집하는 방식이 계속 파일 손상을 일으켜서, 양식 없이 새 문서로 작성)
"""
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pathlib import Path

OUT = Path(r"D:\Cowork\U1-DA2302B_보고서\[NCR] U1-DA2302B (Anion Tower-B) PE Nozzle 파단 및 Rubber Lining 손상 문제점(251121)_clean.docx")
IMG_DIR = Path(r"D:\Cowork\library_for_stationary_equipment\Back_Data\ECMS\ecms_images")

doc = Document()

title = doc.add_heading("보수작업 요청서 [조치완료]", level=1)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

info = doc.add_table(rows=5, cols=2)
info.style = "Light Grid Accent 1"
rows = [
    ("Plant/Unit", "동력팀 / 2단지 수처리"),
    ("Item No.", "U1-DA2302B"),
    ("Item Name", "Anion Tower-B (2B2T-B)"),
    ("Inspection Date", "2025.11.18"),
    ("Inspector", ""),
]
for i, (k, v) in enumerate(rows):
    info.rows[i].cells[0].text = k
    info.rows[i].cells[1].text = v

doc.add_paragraph()
p = doc.add_paragraph()
p.add_run("TITLE: ").bold = True
p.add_run("동력팀 2단지 U1-DA2302B(2B2T-B) PE Nozzle 파단 및 Rubber Lining 손상 문제점").bold = True


def section(title_text):
    h = doc.add_heading(title_text, level=2)
    return h


def bullets(lines):
    for line in lines:
        doc.add_paragraph(line, style="List Bullet")


section("개요")
doc.add_paragraph(
    "동력팀 2단지 2B2T-B(DA2302B) Anion Tower Resin 교체 관련 개방검사 결과, "
    "PE Nozzle 파단 및 Shell 내면 Rubber Lining 손상이 발생하여 보수작업을 요청함."
)

section("Design Data")
bullets([
    "해당법규: 에너지이용합리화법",
    "Item No.(Name): U1-DA2302B (Anion Tower-B)",
    "운전조건: 25℃, 5㎏/㎠.g, Permeated Water Service",
    "재질(Shell/Head): SS400",
    "두께(Shell/Head): 14t / 18t  (Capacity: ID2800×H2500㎜, 부식여유 0㎜)",
])

section("설비이력")
bullets([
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
])

section("문제점")
bullets([
    "PE Nozzle 2EA Mesh 내부 파단 발생 - 동쪽 방향 남쪽#1번, 북쪽#1번 Nozzle에서 파단 발생",
    "Shell 내면 Rubber Lining 손상 7 Point 발생 - 길이 500mm 수준 Mechanical Damage 1 point, "
    "Sight Glass 하단부 Lining 터짐 1 point, 국부 부풀음/터짐 5 point",
    'Top Head 내면 8" Water Inlet Nozzle 주변 부식 Scale 및 Rubber Lining 균열 발생',
])

section("원인")
bullets([
    "운전 중 내부 유체 및 Resin의 유동으로 인해 PE Nozzle에 작용하는 외력이 Joint 연결부에 집중되어 파단 손상 발생한 것으로 추정.",
    "장시간 사용으로 인한 내부 Rubber Lining의 경화 및 노후 손상 추정.",
])

section("대책")
bullets([
    "파단 발생한 남쪽#1번, 북쪽#1번 PE Nozzle 2EA 신규 교체",
    "Rubber Lining 손상 7 Point에 대한 도장보수",
    "[장기대책] 부식 및 Rubber Lining 균열 관련 계획 수립 후 Lining 재시공 또는 방식도장 요함",
])

section("임시조치결과")
doc.add_paragraph("N/A (임시조치 없이 즉시 완전교체 시행)")

section("조치결과 (2025.11.21 조치완료)")
bullets([
    "PE Nozzle 2EA(남쪽#1, 북쪽#1) 신규 교체 완료",
    "Rubber Lining 손상 7 Point 도장보수 완료",
    "교체 Nozzle 및 보수부 육안검사 결과 양호",
])

section("첨부 사진")
photos = [
    (IMG_DIR / "p12_img01.png", "Rubber Lining 손상부", "Shell 내면 Rubber Lining 손상 발생 현황 (2025.11.18)"),
    (IMG_DIR / "p12_img02.png", "PE Nozzle 파단부", "PE Nozzle Mesh 내부 파단 발생 (2025.11.21)"),
    (IMG_DIR / "p12_img03.png", "Top Head 부식 Scale", '8" Water Inlet Nozzle 주변 부식 Scale 및 Lining 균열 (2025.11.18)'),
]
for img_path, name, desc in photos:
    doc.add_picture(str(img_path), width=Inches(4.0))
    cap = doc.add_paragraph()
    cap.add_run(f"● 명칭: {name}   ● 내용: {desc}").italic = True
    doc.add_paragraph()

doc.save(OUT)
print("saved:", OUT)
