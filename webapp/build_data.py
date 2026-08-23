"""
설비 이력 데이터 파싱 → data/equipment.json 생성
소스: ECMS PDF, NCR docx, MAPS docx
"""
import json, os, re, shutil
from pathlib import Path
import fitz  # PyMuPDF

ROOT    = Path(r"D:\Cowork\library_for_stationary_equipment")
OUT_DIR = ROOT / "webapp" / "data"
IMG_DIR = ROOT / "webapp" / "static" / "images"
OUT_DIR.mkdir(exist_ok=True)
IMG_DIR.mkdir(exist_ok=True)

# ── docx 텍스트 추출 ──────────────────────────────────────────────────
import zipfile as zf

def read_docx(path):
    try:
        with zf.ZipFile(path) as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
        text = re.sub(r'<[^>]+>', ' ', xml)
        return re.sub(r'\s+', ' ', text).strip()
    except:
        return ""

# ══════════════════════════════════════════════════════════════════════
# U1-DA2302A 설비 기본정보
# ══════════════════════════════════════════════════════════════════════
equipment = {
    "id":   "U1-DA2302A",
    "name": "ANION TOWER",
    "plant": "동력팀",
    "unit":  "1단지 수처리",
    "tag":   "U1-DA2302A / U1-DA2302B",
    "design_data": {
        "design_pressure": "7 ㎏/㎠",
        "oper_pressure":   "5 ㎏/㎠.g",
        "design_temp":     "40 ℃",
        "oper_temp":       "25 ℃",
        "material":        "SS400 (Shell/Head)",
        "thickness":       "14t / 18t (Shell/Head)",
        "fluid":           "Permeated Water (R/O Water)",
        "capacity":        "ID2800 × H2500 ㎜",
        "corr_allow":      "0 ㎜",
    },
    "history": [],
    "ncr": [],
    "reports": [],
}

# ══════════════════════════════════════════════════════════════════════
# 1. ECMS 이력 파싱
# ══════════════════════════════════════════════════════════════════════
ECMS_PDF = ROOT / "Back_Data" / "ECMS" / "ECMS_U1-DA2302A.pdf"

# 날짜·검사구분·결과 패턴
DATE_PAT   = re.compile(r'(\d{4}-\d{2}-\d{2})')
TYPE_PAT   = re.compile(r'(육안|NDE|기타검사|고정장치OSI)')
RESULT_PAT = re.compile(r'(양호|이상|조치필요)')

def parse_ecms(pdf_path):
    doc = fitz.open(str(pdf_path))
    full_text = ""
    for page in doc:
        full_text += page.get_text() + "\n--- PAGE ---\n"
    doc.close()

    records = []
    # 날짜로 레코드 분할
    chunks = re.split(r'(?=\d{4}-\d{2}-\d{2}\s)', full_text)
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        m_date = DATE_PAT.match(chunk)
        if not m_date:
            continue
        date = m_date.group(1)

        m_type   = TYPE_PAT.search(chunk[:80])
        m_result = RESULT_PAT.search(chunk[:120])

        # 제목 (첫 대괄호 행)
        title_m = re.search(r'\[(?:PM|BM)[^\]]*\]([^\n]+)', chunk)
        title = title_m.group(0).strip() if title_m else chunk[:80].strip()

        # 본문 정리 (--- PAGE --- 제거)
        content = re.sub(r'--- PAGE ---', '', chunk).strip()
        content = re.sub(r'\n{3,}', '\n\n', content)

        records.append({
            "date":    date,
            "source":  "ECMS",
            "type":    m_type.group(1)   if m_type   else "기타",
            "result":  m_result.group(1) if m_result else "",
            "title":   title,
            "content": content,
            "images":  [],
        })

    return records

# ECMS 이미지 복사 및 매핑 (날짜 기준)
def copy_ecms_images():
    src = ROOT / "Back_Data" / "ECMS" / "ecms_images"
    if not src.exists():
        return {}
    mapping = {}
    for f in sorted(src.glob("*.png")):
        # 파일명: p03_img01.png 형식
        m = re.match(r'p(\d+)_img(\d+)', f.stem)
        if m:
            page_no = int(m.group(1))
            dest = IMG_DIR / f.name
            shutil.copy2(f, dest)
            mapping.setdefault(page_no, []).append(f"/static/images/{f.name}")
    return mapping

# 페이지→날짜 대략 매핑 (ECMS 내용 기준)
PAGE_DATE_MAP = {
    3:  ["2019-08-23", "2019-08-24"],
    4:  ["2019-12-04"],
    5:  ["2021-01-05", "2021-01-06"],
    6:  ["2021-01-11", "2021-01-13", "2021-01-14"],
    7:  ["2022-07-14", "2022-07-15"],
    8:  ["2022-07-18"],
    9:  ["2022-07-26", "2022-07-28"],
    10: ["2022-08-02", "2022-08-03", "2022-08-04"],
    11: ["2023-12-15"],
    12: ["2025-11-18", "2025-11-21"],
}

print("ECMS 파싱 중...")
ecms_records = parse_ecms(ECMS_PDF)
img_mapping  = copy_ecms_images()

# 이미지→레코드 연결
date_imgs = {}
for page_no, dates in PAGE_DATE_MAP.items():
    imgs = img_mapping.get(page_no, [])
    for i, date in enumerate(dates):
        # 여러 날짜에 이미지 분배
        if imgs:
            per = max(1, len(imgs) // len(dates))
            chunk = imgs[i*per:(i+1)*per] if i < len(dates)-1 else imgs[i*per:]
            date_imgs[date] = chunk

for rec in ecms_records:
    rec["images"] = date_imgs.get(rec["date"], [])

equipment["history"] = ecms_records
print(f"  ECMS 레코드: {len(ecms_records)}건")

# ══════════════════════════════════════════════════════════════════════
# 2. NCR 파싱
# ══════════════════════════════════════════════════════════════════════
NCR_DIR = ROOT / "Back_Data" / "NCR"

def parse_ncr_status(filename):
    fn = str(filename)
    if "조치완료" in fn: return "조치완료"
    if "임시조치" in fn: return "임시조치"
    return "미조치"

def extract_ncr_date(text, filename):
    # 파일명에서 날짜 추출 (예: 210111 → 2021-01-11)
    m = re.search(r'\((\d{6,8})', str(filename))
    if m:
        d = m.group(1)
        if len(d) == 6:
            return f"20{d[:2]}-{d[2:4]}-{d[4:]}"
        elif len(d) == 8:
            return f"{d[:4]}-{d[4:6]}-{d[6:]}"
    m2 = re.search(r'Inspection Date[^\d]*(\d{4})[.\-](\d{2})[.\-](\d{2})', text)
    if m2:
        return f"{m2.group(1)}-{m2.group(2)}-{m2.group(3)}"
    return ""

def extract_title_from_ncr(text):
    m = re.search(r'TITLE[:\s]+([^\n\[]{5,120})', text)
    return m.group(1).strip() if m else ""

print("NCR 파싱 중...")
ncr_records = []
for docx_file in sorted(NCR_DIR.glob("*.docx")):
    text = read_docx(docx_file)
    status = parse_ncr_status(docx_file.name)
    date   = extract_ncr_date(text, docx_file.name)
    title  = extract_title_from_ncr(text) or docx_file.stem[:60]

    # 문제점·원인·대책·조치결과 추출
    def extract_section(text, label):
        m = re.search(rf'\[{label}\]\s*(.+?)(?=\[원인\]|\[대책\]|\[조치결과\]|\[임시조치\]|$)',
                      text, re.DOTALL)
        return m.group(1).strip()[:500] if m else ""

    ncr_records.append({
        "date":    date,
        "source":  "NCR",
        "status":  status,
        "title":   title,
        "file":    docx_file.name,
        "problem": extract_section(text, "문제점"),
        "cause":   extract_section(text, "원인"),
        "action":  extract_section(text, "대책"),
        "result":  extract_section(text, "조치결과"),
        "images":  [],
    })

equipment["ncr"] = sorted(ncr_records, key=lambda x: x["date"])
print(f"  NCR 레코드: {len(ncr_records)}건")

# ══════════════════════════════════════════════════════════════════════
# 3. MAPS 검사보고서 파싱
# ══════════════════════════════════════════════════════════════════════
MAPS_DIR = ROOT / "Back_Data" / "MAPS_Inspection Report"

print("MAPS 파싱 중...")
report_records = []
for docx_file in sorted(MAPS_DIR.glob("*.docx")):
    text = read_docx(docx_file)
    # 날짜 추출
    m = re.search(r'(\d{4})[.\-/](\d{2})[.\-/](\d{2})', docx_file.name)
    if not m:
        m = re.search(r'(\d{6})', docx_file.name)
        if m:
            d = m.group(1)
            date = f"20{d[:2]}-{d[2:4]}-{d[4:]}"
        else:
            date = ""
    else:
        date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

    rtype = "NCR" if "NCR" in docx_file.name else "검사보고서"
    report_records.append({
        "date":   date,
        "source": "MAPS",
        "type":   rtype,
        "title":  docx_file.stem[:80],
        "file":   docx_file.name,
        "summary": text[:300] if text else "",
    })

equipment["reports"] = sorted(report_records, key=lambda x: x["date"])
print(f"  MAPS 레코드: {len(report_records)}건")

# ══════════════════════════════════════════════════════════════════════
# 저장
# ══════════════════════════════════════════════════════════════════════
out_file = OUT_DIR / "equipment.json"
with open(out_file, "w", encoding="utf-8") as f:
    json.dump({"equipments": [equipment]}, f, ensure_ascii=False, indent=2)

print(f"\n데이터 저장 완료: {out_file}")
print(f"총 이력: ECMS {len(ecms_records)}건 / NCR {len(ncr_records)}건 / MAPS {len(report_records)}건")
