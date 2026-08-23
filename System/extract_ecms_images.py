"""ECMS PDF에서 이미지 추출 — 최근 검사(2025년) 관련 이미지 우선"""
import fitz
import os

PDF_PATH = r"D:\Cowork\library_for_stationary_equipment\ECMS\ECMS_U1-DA2302A.pdf"
OUT_DIR  = r"D:\Cowork\library_for_stationary_equipment\ecms_images"
os.makedirs(OUT_DIR, exist_ok=True)

doc = fitz.open(PDF_PATH)
print(f"총 페이지: {len(doc)}")

saved = []
for page_num in range(len(doc)):
    page = doc[page_num]
    # 페이지 텍스트에서 날짜 확인
    text = page.get_text()

    images = page.get_images(full=True)
    for img_idx, img in enumerate(images):
        xref = img[0]
        base_image = doc.extract_image(xref)
        img_bytes = base_image["image"]
        ext = base_image["ext"]

        # 100KB 미만 소형 이미지(아이콘 등) 제외
        if len(img_bytes) < 50000:
            continue

        filename = f"p{page_num+1:02d}_img{img_idx+1:02d}.{ext}"
        path = os.path.join(OUT_DIR, filename)
        with open(path, "wb") as f:
            f.write(img_bytes)

        # 해당 페이지 텍스트 일부 출력
        date_hint = ""
        for line in text.split("\n"):
            if any(y in line for y in ["2025", "2024", "2023", "2022", "2021", "2019"]):
                date_hint = line.strip()
                break

        print(f"  저장: {filename} ({len(img_bytes)//1024}KB) | 페이지 날짜힌트: {date_hint}")
        saved.append(path)

doc.close()
print(f"\n총 {len(saved)}개 이미지 추출 완료 → {OUT_DIR}")
