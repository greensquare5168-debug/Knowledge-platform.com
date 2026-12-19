#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YOYO點點名：新增兩層分類 —「YOYO點點名 集數」／「YOYO點點名 單元」兩個分類頁
2026-11-29 孝瓏：「是 YOYO點點名 集數，點進去才是第幾季，單元也是 YOYO點點名 單元 點進去才是各單元」
"""
import re, shutil
from pathlib import Path

BASE = Path.home() / "clawd/projects/罐頭音樂/_site/music/company/yoyotv/yoyo點點名"
INDEX = BASE / "index.html"

SEASONS = ["第02季", "第03季", "第04季", "第08季", "第21季"]
IMG_UNIT_DIR = "yoyo點點名-圖像單元"

s = INDEX.read_text(encoding="utf-8")
m = re.search(r'<div class="album-card"><h1>([^<]+)</h1>(.*?)</div></div></div>', s, re.S)
assert m, "album-card not matched"
title, inner = m.group(1), m.group(2)

items = re.findall(r'<li><a class="row" href="([^"]+)"><span class="rn">([^<]+)</span>.*?</li>',
                   inner, re.S)
print("items", len(items))

# 分類
sea, unit = [], []
for href, name in items:
    if any(k in name for k in SEASONS):
        sea.append((href, name))
    elif "圖像單元" in href:
        continue          # 直接進「單元」清單改名
    else:
        unit.append((href, name))
# 圖像單元（站上目錄叫「？」→ 改名）
unit.append(("./" + IMG_UNIT_DIR + "/", "YOYO點點名 圖像單元"))

# 排序季
def sn(n):
    mm = re.search(r"第(\d+)季", n)
    return int(mm.group(1)) if mm else 999
sea.sort(key=lambda x: sn(x[1]))

LI = ('<li><a class="row" href="{h}"><span class="rn">{n}</span><span class="muted"></span>'
      '<span class="ytbadge ytempty" aria-hidden="true">▶</span><span class="go" '
      'style="display:inline-flex;align-items:center;justify-content:center;height:18px;'
      'line-height:1;transform:translateY(0.5px)">›</span></a></li>')


def build(kind, rows):
    """產生分類頁（同層目錄，麵包屑 4 層）"""
    tpl = s
    # 標題
    tpl = re.sub(r'<title>[^<]+</title>',
                 f'<title>YOYO點點名 {kind}｜圖書館音樂研究所</title>', tpl, count=1)
    # 內容
    body = f'<div class="album-card"><h1>YOYO點點名 {kind}</h1><ul class="albumlist">' + \
           "".join(LI.format(h=h, n=n) for h, n in rows) + "</ul></div></div></div>"
    tpl = tpl[:m.start()] + body + tpl[m.end():]
    # 麵包屑多一層：原 …→yoyo點點名→ 這裡 → 追加
    return tpl


# --- 季集頁 ---
p_sea = BASE / "episode"
p_sea.mkdir(exist_ok=True)
tpl_sea = build("集數", sea)  # 顯示名 季集→集數（2026-12-19 孝瓏）
# 修正標題顯示（tbody 標題已是「YOYO點點名 集數」；清單項名已是「YOYO點點名 第0X季」ok）
(p_sea / "index.html").write_text(tpl_sea, encoding="utf-8")

# --- 單元頁 ---
p_unit = BASE / "單元"
p_unit.mkdir(exist_ok=True)
tpl_unit = build("單元", unit)
(p_unit / "index.html").write_text(tpl_unit, encoding="utf-8")

# --- 上層 index 改成只有三格：季集 / 單元 ---
CARD = ('<li><a class="row" href="{h}"><span class="rn">{n}</span><span class="muted"></span>'
        '<span class="ytbadge ytempty" aria-hidden="true">▶</span><span class="go" '
        'style="display:inline-flex;align-items:center;justify-content:center;height:18px;'
        'line-height:1;transform:translateY(0.5px)">›</span></a></li>')
top = (CARD.format(h="./episode/", n="YOYO點點名 集數") +
       CARD.format(h="./單元/", n="YOYO點點名 單元"))
news = s[:m.start()] + f'<div class="album-card"><h1>{title}</h1><ul class="albumlist">' + \
       top + "</ul></div></div></div>" + s[m.end():]
INDEX.write_text(news, encoding="utf-8")
print("done: 季集", len(sea), "單元", len(unit))
