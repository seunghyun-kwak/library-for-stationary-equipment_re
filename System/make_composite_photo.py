# -*- coding: utf-8 -*-
"""3장의 실제 사진을 1장짜리 합성 이미지로 합친다.
(문서에 이미지가 2장 이상 들어가면 저장 시 파일이 손상되는 현상이 확인되어,
 여러 장을 넣어야 하는 경우 1장으로 합성해서 문서당 이미지 1개만 삽입한다.)
"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

IMG_DIR = Path(r"D:\Cowork\library_for_stationary_equipment\Back_Data\ECMS\ecms_images")
OUT = Path(r"D:\Cowork\library_for_stationary_equipment\Back_Data\ECMS\ecms_images\composite_2302b_251118.png")

files = [
    (IMG_DIR / "p12_img01.png", "① Rubber Lining 손상부"),
    (IMG_DIR / "p12_img02.png", "② PE Nozzle 파단부"),
    (IMG_DIR / "p12_img03.png", "③ Top Head 부식 Scale"),
]

TARGET_H = 500
LABEL_H = 40
PAD = 10

imgs = []
for path, label in files:
    im = Image.open(path).convert("RGB")
    w, h = im.size
    new_w = int(w * TARGET_H / h)
    im = im.resize((new_w, TARGET_H))
    imgs.append((im, label))

total_w = sum(im.width for im, _ in imgs) + PAD * (len(imgs) + 1)
total_h = TARGET_H + LABEL_H + PAD * 2

canvas = Image.new("RGB", (total_w, total_h), "white")
draw = ImageDraw.Draw(canvas)
try:
    font = ImageFont.truetype("malgun.ttf", 22)
except Exception:
    font = ImageFont.load_default()

x = PAD
for im, label in imgs:
    canvas.paste(im, (x, LABEL_H + PAD))
    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    draw.text((x + (im.width - tw) // 2, 8), label, fill="black", font=font)
    x += im.width + PAD

canvas.save(OUT)
print("saved:", OUT, canvas.size)
