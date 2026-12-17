#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YOYO點點名 index 頁：分成三類（季集／單元／圖像單元），每類用橫線標題分隔
2026-11-29 孝瓏：「我要給 yoyo點點名裡面分類一下，季集、單元、圖像單元」
"""
import re
from pathlib import Path

P = (Path.home() / "clawd/projects/罐頭音樂/_site/library-music-lab/yoyotv"
     / "yoyo點點名/index.html")

GROUPS = [
    ("季集", ["第02季", "第03季", "第04季", "第08季", "第21季"]),
    ("圖像單元", ["圖像單元"]),   # 目前站上目錄名稱沒帶這三個字 → 需先建頁/改目錄才會歸到這類
]
DEFAULT = "單元"

s = P.read_text(encoding="utf-8")
if 'class="unit ad ycat"' in s:
    print("skip (already categorized)")
    raise SystemExit

m = re.search(r'<ul class="albumlist">(.*?)</ul>', s, re.S)
assert m
inner = m.group(1)
items = re.findall(r'<li>.*?</li>', inner, re.S)
print("items", len(items))


def cat_of(name):
    for cat, keys in GROUPS:
        for k in keys:
            if k in name:
                return cat
    return DEFAULT


buckets = {"季集": [], "單元": [], "圖像單元": []}
for it in items:
    nm = re.search(r'<span class="rn">([^<]+)</span>', it).group(1)
    buckets[cat_of(nm)].append((nm, it))

# 排序：季集按季號；其他維持原順序
def seaonum(n):
    m2 = re.search(r"第(\d+)季", n)
    return int(m2.group(1)) if m2 else 999
buckets["季集"].sort(key=lambda x: seaonum(x[0]))

out = []
for cat in ["季集", "單元", "圖像單元"]:
    rows = buckets[cat]
    if not rows:
        continue
    if out:
        out.append('<div class="blankline">&nbsp;</div>')
    out.append(f'<div class="unit ad ycat" data-label="{cat}">{cat}</div>')
    out.append('<ul class="albumlist">' + "".join(it for _, it in rows) + "</ul>")

s = s[:m.start()] + "\n".join(out) + s[m.end():]
P.write_text(s, encoding="utf-8")
for cat in buckets:
    print(cat, len(buckets[cat]), [n for n, _ in buckets[cat]])
