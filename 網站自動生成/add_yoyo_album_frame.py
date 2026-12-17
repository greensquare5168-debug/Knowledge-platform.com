#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YOYO點點名專輯：五個專輯頁最上面加封面框（2026-11-29 孝瓏：「yoyo點點名專輯五個用框」）"""
from pathlib import Path

BASE = Path.home() / "clawd/projects/罐頭音樂/_site/library-music-lab/yoyotv/yoyo點點名/yoyo點點名專輯"
NAMES = {1: "yoyo-album1", 2: "yoyo-album2", 3: "yoyo-album3", 4: "yoyo-album4", 5: "yoyo-album5"}
DIRS = {
    1: "yoyo點點名專輯1-親子搖擺童樂會",
    2: "yoyo點點名專輯2-懶人樹小步舞",
    3: "yoyo點點名專輯3-yoyo-love-you",
    4: "yoyo點點名專輯4-快樂木屐鞋",
    5: "yoyo點點名專輯5-郊遊點點名",
}

TPL = ('<div class="entryimg"><img src="../../../../../assets/covers/yoyo-albums/{img}.jpg" '
       'alt="{alt}" loading="lazy"></div>')

for n, d in DIRS.items():
    p = BASE / d / "index.html"
    s = p.read_text(encoding="utf-8")
    marker = "assets/covers/yoyo-albums/"
    if marker in s:
        print(n, "skip (already framed)")
        continue
    i = s.find('<div class="album-card"><h1>')
    assert i >= 0, d
    j = s.find("</h1>", i) + len("</h1>")
    alt = f"YOYO點點名專輯{n}"
    block = TPL.format(img=NAMES[n], alt=alt)
    s = s[:j] + "\n  " + block + s[j:]
    p.write_text(s, encoding="utf-8")
    print(n, "framed ->", p.relative_to(BASE))
