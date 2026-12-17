#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YOYO點點名專輯頁：五張專輯加封面框（2026-11-29 孝瓏：「yoyo點點名專輯五個用框」）"""
import os, shutil, re
from PIL import Image
from pathlib import Path

SITE = Path.home() / "clawd/projects/罐頭音樂/_site"
BASE = SITE / "library-music-lab/yoyotv/yoyo點點名/yoyo點點名專輯"
INB = Path.home() / ".openclaw/media/inbound"
# 圖片來源（1~5 集）
SRC = {
    1: INB / "e1ca4b65-90c2-4b37-a796-512538e6c08f.png",
    2: INB / "d2c33977-b48e-4264-89ee-02a8d0101a5b.png",
    3: INB / "5e309a1c-1e56-441c-98ce-52dad7cb25c7.png",
    4: INB / "cc803d19-c5b4-4d15-870e-03c3b778c7cb.png",
    5: INB / "c7c3a255-54cd-40e8-b54b-c57c7b3ca6de.png",
}
COVERS = SITE / "assets/covers/yoyo-albums"
COVERS.mkdir(parents=True, exist_ok=True)

# 1) 第 1 張是實體拍攝照（木桌背景＋封膜反光）→ 裁成 DVD 封面比例
img = Image.open(SRC[1]).convert("RGB")
print("original", img.size, img.size[0] / img.size[1])
# 目標 0.7 (DVD 封面 精裝盒比例)
target_ratio = 0.70
w, h = img.size
cur = w / h
if cur > target_ratio:
    nw = int(h * target_ratio)
    left = (w - nw) // 2
    img2 = img.crop((left, 0, left + nw, h))
else:
    nh = int(w / target_ratio)
    top = (h - nh) // 2
    img2 = img.crop((0, top, w, top + nh))
img2.save("/tmp/yoyo_album1_crop_preview.jpg", quality=90)
print("cropped", img2.size)

# 2) 輸出成統一尺寸 webp（長邊 700）
NAMES = {1: "yoyo-album1", 2: "yoyo-album2", 3: "yoyo-album3", 4: "yoyo-album4", 5: "yoyo-album5"}
for n, p in SRC.items():
    im = Image.open(p).convert("RGB")
    im.thumbnail((700, 700), Image.LANCZOS)
    out = COVERS / f"{NAMES[n]}.jpg"
    im.save(out, quality=90, optimize=True)
    print(n, im.size, out.name, out.stat().st_size)
