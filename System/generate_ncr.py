"""
NCR 조치완료 생성 (v5)
- 기존 NCR조치완료 파일을 베이스로 복사 후 내용 교체
- 사진 크기: 기존 NCR 기준 (3.3인치 수준)
"""
import zipfile, shutil, re, os
from lxml import etree
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from copy import deepcopy

BASE    = r"D:\Cowork\library_for_stationary_equipment\NCR\[NCR조치완료] U1-DA2302A의 Water Inlet Nozzle 부식 발생 문제점(210119).docx"
OUTPUT  = r"D:\Cowork\library_for_stationary_equipment\[NCR조치완료] 동력팀 2단지 U1-DA2302B PE Nozzle 파단 및 Rubber Lining 손상 문제점(251121).docx"
IMG_DIR = r"D:\Cowork\library_for_stationary_equipment\ecms_images"
LOGO    = r"D:\Cowork\library_for_stationary_equipment\logo_candidate4.png"

HISTORY = [
    ("2019.08.23", '8" Water Inlet Nozzle 내부부식 PinHole Leak 발생 (부식율 71%)\n'
                   '        → 2019.08.24 Nozzle Neck+Flange 신규교체, 방식도장 완료'),
    ("2019.12.04", "[OSI] Foundation 2개소 Concrete 박리·균열, Platform Handrail Mid-bar Cutting 확인"),
    ("2021.01.05", "PE Nozzle Thread 파단 → Resin 유실 발생 → 2021.01.06 PE Nozzle 신규교체"),
    ("2021.01.11", '8" Water Inlet Nozzle 용접부 관통 2개소 (두께감소율 72%)\n'
                   '        → 2021.01.13/14 Nozzle 신규교체 + 방식도장 완료'),
    ("2022.07.14", "PE Nozzle 1EA 탈락, Top Head 내면 Pitting Corrosion 심함 (잔존두께 3.8mm, 감소율 79%)"),
    ("2022.07.18", "Top Head/Shell 상부 1300mm 구간 Pitting Corrosion, 부식깊이 Max. 13.22mm"),
    ("2022.08.02", '8" Inlet Nozzle Nozzle Neck 전둘레 Jacketing 보수, 비파괴검사(MT) 양호'),
    ("2022.08.03", "Top Head/Shell 상부 육성용접(31 Point) 및 도장보수 완료"),
    ("2022.08.04", "PE Nozzle 1EA 신규교체, 전체 PE Nozzle 끝단 Rubber Sheet 보강 완료"),
    ("2023.12.15", "[OSI] Foundation Concrete 박리·균열, Handrail Mid-bar Cutting 지속 미조치 확인"),
]

# ── 베이스 파일 복사 ──────────────────────────────────────────────────
shutil.copy2(BASE, OUTPUT)
doc = Document(OUTPUT)

# ── 헬퍼: 단락 텍스트 교체 (기존 run 서식 최대한 유지) ─────────────
def set_para_text(para, new_text):
    """첫 번째 run의 서식을 유지하면서 텍스트 교체"""
    if not para.runs:
        para.add_run(new_text)
        return
    # 첫 run 서식 저장
    r0 = para.runs[0]
    bold  = r0.bold
    size  = r0.font.size
    color = None
    try:
        color = r0.font.color.rgb
    except:
        pass
    # 모든 run 제거
    for r in para.runs:
        r.text = ""
    # 첫 run에 새 텍스트 입력
    r0.text = new_text
    r0.bold = bold
    if size: r0.font.size = size
    if color:
        try: r0.font.color.rgb = color
        except: pass

# ── 헬퍼: 전체 단락 텍스트 검색 ──────────────────────────────────────
def full_text(para):
    return "".join(r.text for r in para.runs)

# ── 헬퍼: 이미지 단락 여부 ────────────────────────────────────────────
def has_image(para):
    return para._element.find('.//' + qn('w:drawing')) is not None

# ── 헬퍼: 단락 내 이미지를 새 이미지로 교체 ──────────────────────────
def replace_image_in_para(para, new_img_path, width_inches=3.3):
    """단락의 첫 번째 이미지를 새 파일로 교체"""
    if not os.path.exists(new_img_path):
        return False
    # 기존 drawing 요소 제거
    drawings = para._element.findall('.//' + qn('w:drawing'))
    for d in drawings:
        d.getparent().remove(d)
    # 새 이미지 삽입
    run = para.add_run()
    run.add_picture(new_img_path, width=Inches(width_inches))
    return True

# ══════════════════════════════════════════════════════════════════════
# 헤더: 로고 교체
# ══════════════════════════════════════════════════════════════════════
for section in doc.sections:
    header = section.header
    for para in header.paragraphs:
        if has_image(para):
            replace_image_in_para(para, LOGO, width_inches=2.2)
            break

# ══════════════════════════════════════════════════════════════════════
# 본문 단락 및 표 내용 교체
# ══════════════════════════════════════════════════════════════════════
all_paras = []
for para in doc.paragraphs:
    all_paras.append(("p", para))
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                all_paras.append(("t", para))

for kind, para in all_paras:
    t = full_text(para)

    # 기본 헤더 항목
    if "동력1파트" in t and "수처리" in t:
        set_para_text(para, t.replace("동력1파트 / 수처리", "동력팀 / 2단지 수처리")
                              .replace("동력1파트", "동력팀"))
    if "U1- DA2302A" in t or ("U1-DA2302A" in t and "Item No" in t):
        set_para_text(para, t.replace("U1- DA2302A", "U1-DA2302B")
                              .replace("U1-DA2302A", "U1-DA2302B"))
    if "2B2T-A Anion Tower" in t:
        set_para_text(para, t.replace("2B2T-A Anion Tower", "Anion Tower-B (2B2T-B)"))
    if "2021.01.11" in t and "Inspection" in t:
        set_para_text(para, t.replace("2021.01.11", "2025.11.18"))
    if "이채경" in t or "유정우" in t:
        set_para_text(para, "")
    if "IR2000004856" in t:
        set_para_text(para, "")

    # TITLE
    if "Water Inlet Nozzle 부식 발생 문제점" in t:
        set_para_text(para, "TITLE: 동력팀 2단지 U1-DA2302B(2B2T-B) PE Nozzle 파단 및 Rubber Lining 손상 문제점")

    # [개요]
    if "Resin 유실 발생으로 인한 개방검사" in t:
        set_para_text(para, "□ 동력팀 2단지 2B2T-B(DA2302B) Anion Tower Resin 교체 관련 개방검사 결과,\n"
                            "  PE Nozzle 파단 및 Shell 내면 Rubber Lining 손상이 발생하여 보수작업을 요청함.")

    # [Design Data] 운전조건
    if "Demineralized Water Service" in t and "운전조건" in t:
        set_para_text(para, "□ 운전조건: 25℃,  5㎏/㎠.g,  Permeated Water Service")
    if "U 1- D A2302A(Anion Tower)" in t or "U1-DA2302A(Anion Tower)" in t:
        set_para_text(para, "□ Item No.(Name) : U1-DA2302B (Anion Tower-B)")

    # [설비이력] 기존 내용 → 새 이력으로 교체
    if "2019 . 08.23" in t or "2019.08.23" in t and "Water Inlet Nozzle" in t:
        history_text = "\n".join(f"□ {d} : {desc}" for d, desc in HISTORY)
        set_para_text(para, history_text)

    # [문제점] 기존 내용 교체
    if "2B2T Top Head" in t or ("Nozzle Neck" in t and "240°" in t):
        set_para_text(para,
            "□ PE Nozzle 2EA Mesh 내부 파단 발생\n"
            "  - 동쪽 방향의 남쪽#1번, 북쪽#1번 Nozzle에서 파단 발생\n\n"
            "□ Shell 내면 Rubber Lining 손상 7 Point 발생\n"
            "  - 길이 500mm 수준의 Mechanical Damage 1 point\n"
            "  - Sight Glass 하단부 Lining 터짐 1 point\n"
            "  - 경미한 Lining 부풀음으로 국부적인 터짐 5 point\n\n"
            '□ Top Head 내면 8" Water Inlet Nozzle 주변 부식 Scale 및 Rubber Lining 균열 발생')

    # [원인]
    if "Caustic Corrosion" in t:
        set_para_text(para,
            "□ 운전 중 내부 유체 및 Resin의 유동으로 인하여 PE Nozzle에 작용하는 외력이\n"
            "  Joint 연결부에 집중되어 파단 손상 발생한 것으로 추정.\n"
            "□ 장시간 사용으로 인한 내부 Rubber Lining의 경화 및 노후 손상 추정.")

    # [대책]
    if "내부부식 및 관통 발생 8" in t or ("Water Inlet Nozzle 신규교체" in t and "대책" not in t and "Nozzle S" in t):
        set_para_text(para,
            "□ 파단 발생한 남쪽#1번, 북쪽#1번 PE Nozzle 2EA 신규 교체\n"
            "□ Rubber Lining 손상 7 Point에 대한 도장보수\n"
            "  [장기대책] 부식 및 Rubber Lining 균열 관련 계획 수립 후 Lining 재시공 또는 방식도장 요함.")
    if "2019년8월 Nozzle 신규교체" in t:
        set_para_text(para, "")

    # [조치결과] 날짜
    if "2021.1.18" in t:
        set_para_text(para, t.replace("2021.1.18", "2025.11.21"))

    # [조치결과] 내용
    if "Inlet Distributor 취외 후 내부 W ater Inlet Nozzle 교체 완료" in t or \
       "Water Inlet Nozzle 의 내부부식 발생 관련 교체 보수 완료" in t:
        set_para_text(para,
            "□ 파단 발생한 남쪽#1번, 북쪽#1번 PE Nozzle 2EA에 대하여 PE Nozzle 및 Mesh 교체 완료.\n"
            "  - 교체 후 육안검사 결과, PE Nozzle Thread 연결부 조립 상태 및 Mesh 설치 상태 양호.\n"
            "□ [장기대책] 부식 및 Rubber Lining 균열 발생 관련 계획 수립 후\n"
            "  Lining 재시공 또는 방식도장 실시 예정.")

# ══════════════════════════════════════════════════════════════════════
# 이미지 교체 (표 안의 이미지 셀)
# ══════════════════════════════════════════════════════════════════════
new_images = [
    os.path.join(IMG_DIR, "p12_img01.png"),  # 문제점 1 (Rubber Lining 손상)
    os.path.join(IMG_DIR, "p12_img02.png"),  # 문제점 2 (PE Nozzle 파단)
    os.path.join(IMG_DIR, "p12_img03.png"),  # 조치결과 (PE Nozzle 교체완료)
]
new_captions = [
    "Rubber Lining 손상 발생 현황 (2025.11.18)",
    "PE Nozzle Mesh 내부 파단 발생 (2025.11.21)",
    "PE Nozzle 및 Mesh 교체 완료 (2025.11.21)",
]

img_idx = 0
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                if has_image(para) and img_idx < len(new_images):
                    replace_image_in_para(para, new_images[img_idx], width_inches=3.3)
                    img_idx += 1

# 캡션 교체 (이미지 다음 단락들)
cap_idx = 0
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            paras = cell.paragraphs
            for i, para in enumerate(paras):
                t = full_text(para)
                # 기존 캡션 패턴 (명칭: / 내용:)
                if ("명칭" in t or "내용" in t or "Water Inlet" in t or "Nozzle" in t) \
                   and not has_image(para) and cap_idx < len(new_captions):
                    if "명칭" in t:
                        set_para_text(para, new_captions[cap_idx])
                        cap_idx += 1

doc.save(OUTPUT)
size_kb = os.path.getsize(OUTPUT) // 1024
print(f"완료: {OUTPUT}")
print(f"파일 크기: {size_kb} KB")
