# -*- coding: utf-8 -*-
"""U1-DA2302B(Anion Tower-B) 개방검사 보고서 - 처음부터 새로 만드는 클린 docx."""
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pathlib import Path

OUT = Path(r"D:\Cowork\U1-DA2302B_보고서\[개방검사 보고서] U1-DA2302B (Anion Tower-B)_251118_clean.docx")
IMG_DIR = Path(r"D:\Cowork\library_for_stationary_equipment\Back_Data\ECMS\ecms_images")

doc = Document()

title = doc.add_heading("Inspection Report", level=1)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

info = doc.add_table(rows=5, cols=2)
info.style = "Light Grid Accent 1"
rows = [
    ("Plant/Unit", "동력팀 / 2단지 수처리"),
    ("Item(Line) No.", "U1-DA2302B"),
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
p.add_run("U1-DA2302B(Anion Tower-B) Resin교체 개방검사 보고서").bold = True


def section(text, level=2):
    return doc.add_heading(text, level=level)


def bullets(lines):
    for line in lines:
        doc.add_paragraph(line, style="List Bullet")


section("개요")
doc.add_paragraph(
    "동력팀 2단지 U1-DA2302B(2B2T-B) Anion Tower Resin 교체를 위한 정기 개방검사 실시 중 "
    "PE Nozzle 파단 및 Rubber Lining 손상이 확인되어 NCR 발행 후 보수 완료함."
)

section("Design Data")
bullets([
    "해당법규: 에너지이용합리화법",
    "Item(Line) No.(Name): U1-DA2302B (Anion Tower-B)",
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

section("1. 육안검사 결과 - 요약")
summary = doc.add_table(rows=8, cols=2)
summary.style = "Light Grid Accent 1"
summary.rows[0].cells[0].text = "부품명/구분"
summary.rows[0].cells[1].text = "검사결과 및 내용 요약"
summary_rows = [
    ("Shell 내면(Rubber Lining)", "손상 7개소 확인(Mechanical Damage 1, Sight Glass 하단 터짐 1, 국부 부풀음/터짐 5) → 도장보수 완료(2025.11.21)"),
    ("Nozzle(PE Nozzle/Distributor)", "Mesh 내부 파단 2EA(남측#1, 북측#1) → 신규 교체 완료(2025.11.21)"),
    ("기타 특이사항", 'Top Head 내면 8" Water Inlet Nozzle 주변 부식 Scale 및 Rubber Lining 균열 확인'),
    ("NDE(PT 등)", "해당없음 (금회 육안검사 및 교체 위주 시행, 별도 NDE 미실시)"),
    ("계획작업사항", "Rubber Lining 손상부 재시공 또는 방식도장 계획 수립 필요(장기대책)"),
    ("보수작업(NCR)", "NCR 발행 - PE Nozzle 파단 및 Rubber Lining 손상 문제점 (2025.11.21 조치완료)"),
    ("차기 반영사항", "Foundation Concrete 박리·균열, Platform Handrail Mid-bar Cutting 미조치건 반영 요"),
]
for i, (k, v) in enumerate(summary_rows, start=1):
    summary.rows[i].cells[0].text = k
    summary.rows[i].cells[1].text = v

section("1) 내부 상태 (Resin 교체 개방검사)")
bullets([
    "Shell 내면(Rubber Lining): 손상 7개소 확인 - Mechanical Damage 1개소(길이 500mm), "
    "Sight Glass 하단부 Lining 터짐 1개소, 국부 부풀음/터짐 5개소 → 2025.11.21 도장보수 완료",
    "Nozzle/Distributor(PE Nozzle, Mesh): 2EA Mesh 내부 파단 확인 - 동쪽 방향 남쪽#1번, 북쪽#1번 "
    "Nozzle에서 파단 발생 → 2025.11.21 PE Nozzle 2EA 신규 교체 완료",
])

section("2) Top Head 및 외부 상태")
bullets([
    'Top Head 내면(부식/Scale/Lining균열): 8" Water Inlet Nozzle 주변 부식 Scale 및 Rubber Lining 균열 확인',
    "Shell 외면(도장,보온): 특이사항 없음(양호)",
    "Nozzle Flange/용접부: 특이사항 없음(양호)",
    "Platform/Ladder: Handrail Mid-bar Cutting 미조치 지속(2019.12.04 발견, 2023.12.15 재확인)",
    "Foundation: Concrete 박리·균열 미조치 지속(2019.12.04 발견, 2023.12.15 재확인)",
    "Support/Earth Lug: 특이사항 없음(양호)",
    "Piping(연결배관): 특이사항 없음(양호)",
])

section("3) 기타")
bullets([
    "Manhole 개폐 및 Gasket 상태: 양호",
    "기타 구조물 특이사항: 없음",
])

section("4) 육안 상 Leak 흔적")
doc.add_paragraph("Leak 발생으로 의심되는 흔적, 징후없이 건전한 상태임.")

section("5) External 상태")
bullets([
    "외부부식: 특이사항 없음(양호)",
    "도장, 보온시공 상태: 양호",
    "기타 구조물 특이사항: 없음",
])

section("2. 특수검사 결과(IRIS/ECT)")
doc.add_paragraph("해당없음 (Tower 설비로 Tube Bundle 없음 - IRIS/ECT 대상 아님)")

section("3. 비파괴검사(NDE) 결과")
bullets([
    "검사부위 및 방법: 해당없음 (금회 별도 NDE 미실시)",
    "검사결과: -",
])

section("4. 초음파 두께측정결과")
doc.add_paragraph(
    '검사결과: 금회 정기 두께측정 미실시. (과거이력) 2021.01 8" Water Inlet Nozzle Neck 두께감소율 '
    "72%(공칭8.18t→최소2.32mm), 2022.07 Top Head/Shell Pitting깊이 Max 13.22mm"
)
thick = doc.add_table(rows=3, cols=6)
thick.style = "Light Grid Accent 1"
thick.rows[0].cells[0].text = "Part"
thick.rows[0].cells[1].text = "도면두께"
for i, deg in enumerate(["0˚", "90˚", "180˚", "270˚"], start=2):
    thick.rows[0].cells[i].text = deg
for r, (part, t) in enumerate([("Shell", "14"), ("Head", "18")], start=1):
    thick.rows[r].cells[0].text = part
    thick.rows[r].cells[1].text = t
    for c in range(2, 6):
        thick.rows[r].cells[c].text = "미실시"

section("5. 계획 작업사항")
bullets([
    "Rubber Lining 손상부 재시공 또는 방식도장 계획 수립 필요(장기대책)",
    "차기 개방검사 시 Foundation/Platform 미조치건 함께 시공 검토",
])

section("6. 보수 작업사항(NCR)")
bullets([
    "NCR 발행: 동력팀 2단지 U1-DA2302B(2B2T-B) PE Nozzle 파단 및 Rubber Lining 손상 문제점",
    "조치완료(2025.11.21): PE Nozzle 2EA 신규교체, Rubber Lining 7개소 도장보수",
])

section("7. 검사의견 및 차기 정수 시 반영사항")
bullets([
    "Foundation Concrete 박리·균열, Platform Handrail Mid-bar Cutting - 수년째 미조치 상태로 차기 정수 시 반드시 조치 요망",
    "Rubber Lining 노후화 진행 중으로 판단되며 전면 재시공 여부 장기 계획 수립 검토 필요",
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
