"""
New_Report/Form 내 모든 docx 파일 머리글 로고를 logo_candidate4.png로 교체
- zipfile로 직접 조작 (python-docx 우회)
- 가로 크기 유지, 세로는 로고 비율에 맞게 자동 조정
"""
import zipfile, shutil, io, re, struct
from pathlib import Path

FORM_DIR  = Path(r"D:\Cowork\library_for_stationary_equipment\New_Report\Form")
LOGO_PATH = Path(r"D:\Cowork\library_for_stationary_equipment\webapp\static\images\logo_candidate4.png")

LOGO_BYTES = LOGO_PATH.read_bytes()

# PNG 픽셀 크기 추출 (IHDR chunk)
def get_png_size(data):
    w = struct.unpack(">I", data[16:20])[0]
    h = struct.unpack(">I", data[20:24])[0]
    return w, h

LOGO_W, LOGO_H = get_png_size(LOGO_BYTES)  # 1041 × 226

def get_rels(zf, header_name):
    """header*.xml의 관계 파일에서 image rId → target 매핑 반환"""
    rel_path = header_name.replace("word/", "word/_rels/") + ".rels"
    if rel_path not in zf.namelist():
        return {}
    xml = zf.read(rel_path).decode("utf-8")
    return dict(re.findall(r'Id="(rId\d+)"[^/]*/?\s*Type="[^"]*image[^"]*"\s*Target="([^"]+)"', xml))

def find_logo_in_header(zf, header_name, rels):
    """header XML에서 첫 번째 이미지의 rId 반환"""
    xml = zf.read(header_name).decode("utf-8")
    m = re.search(r'r:embed="(rId\d+)"', xml)
    return m.group(1) if m else None

def update_image_size_in_header(xml_bytes, old_cx, new_cy):
    """cx는 유지, cy만 비율에 맞게 교체"""
    xml = xml_bytes.decode("utf-8")
    xml = re.sub(
        rf'(<wp:extent cx="{old_cx}" cy=")(\d+)(")',
        lambda m: m.group(1) + str(new_cy) + m.group(3),
        xml, count=1
    )
    xml = re.sub(
        rf'(<a:ext cx="{old_cx}" cy=")(\d+)(")',
        lambda m: m.group(1) + str(new_cy) + m.group(3),
        xml, count=1
    )
    return xml.encode("utf-8")

def process_docx(doc_path):
    if not zipfile.is_zipfile(doc_path):
        return False, "ZIP 아님"

    zf = zipfile.ZipFile(doc_path, "r")
    names = zf.namelist()

    # 모든 header*.xml 탐색
    headers = sorted(n for n in names if re.match(r"word/header\d+\.xml$", n))
    if not headers:
        zf.close()
        return False, "헤더 없음"

    logo_header = None
    logo_rid    = None
    logo_target = None

    for hname in headers:
        rels = get_rels(zf, hname)
        rid  = find_logo_in_header(zf, hname, rels)
        if rid and rid in rels:
            logo_header  = hname
            logo_rid     = rid
            logo_target  = "word/" + rels[rid]
            break

    if not logo_target:
        zf.close()
        return False, "이미지 없음"

    # 현재 header XML에서 cx 값 추출
    header_xml = zf.read(logo_header).decode("utf-8")
    cx_m = re.search(r'<wp:extent cx="(\d+)"', header_xml)
    if not cx_m:
        zf.close()
        return False, "cx 값 없음"

    old_cx = int(cx_m.group(1))
    new_cy = int(old_cx * LOGO_H / LOGO_W)   # 비율 유지

    # 새 ZIP 생성 (메모리)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zf.infolist():
            if item.filename == logo_target:
                zout.writestr(item, LOGO_BYTES)        # 이미지 교체
            elif item.filename == logo_header:
                updated = update_image_size_in_header(
                    zf.read(item), old_cx, new_cy
                )
                zout.writestr(item, updated)           # cy 업데이트
            else:
                zout.writestr(item, zf.read(item))     # 나머지 그대로
    zf.close()

    doc_path.write_bytes(buf.getvalue())
    return True, f"{logo_target} ({old_cx}→cy:{new_cy})"

# ── 실행 ─────────────────────────────────────────────────────────────
ok, skip, fail = [], [], []

for f in sorted(FORM_DIR.glob("*.docx")):
    success, msg = process_docx(f)
    if success:
        ok.append(f.name)
        print(f"  [OK]   {f.name}")
    elif "없음" in msg:
        skip.append(f.name)
        print(f"  [SKIP] {f.name}  ({msg})")
    else:
        fail.append(f.name)
        print(f"  [FAIL] {f.name}  → {msg}")

print(f"\n완료: {len(ok)}개 교체 / {len(skip)}개 건너뜀 / {len(fail)}개 실패")
