#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YOYO點點名 單元 index（孝瓏 2026-11-29 20:08：「單元頁的頁面變成這樣了，圖片應該要去掉左右黑色部分才對」）
→ 比照「YOYO點點名專輯」index：清單改成 5 格方框卡片（albumlist cards）
   封面 = assets/covers/yoyo-units/<slug>.jpg（4:3 已去黑邊），缺圖則用灰底「?」佔位
說明：原清單沒有圖片、卻出現破版黑塊 → 統一改卡片式（有圖就顯示圖，沒圖顯示問號）
"""
import re
from pathlib import Path

SITE = Path.home() / "clawd/projects/罐頭音樂/_site"
P = SITE / "library-music-lab/yoyotv/yoyo點點名/單元/index.html"
COVER_DIR = "assets/covers/yoyo-units"
REL = "../../../../" + COVER_DIR  # 單元頁深度 4 層

s = P.read_text(encoding="utf-8")
if 'albumlist cards' in s:
    print("skip (already cards)")
    raise SystemExit

m = re.search(r'<ul class="albumlist">(.*?)</ul>', s, re.S)
assert m, "albumlist not found"
items = re.findall(r'<a class="row" href="([^"]+)"><span class="rn">([^<]+)</span>', m.group(1))
assert items, "no items"

coverdir = SITE / COVER_DIR


def slug(href):
    import urllib.parse
    t = urllib.parse.unquote(href.rstrip('/').split('/')[-1])
    return t


out = ['<ul class="albumlist cards">']
for href, name in items:
    sl = slug(href)
    img = coverdir / (sl + ".jpg")
    if img.exists():
        cover = ('<span class="cover" style="background-image:url(\'%s/%s.jpg\')"></span>'
                 % (REL, sl))
    else:
        cover = '<span class="cover"><span class="coverph">?</span></span>'
    out.append(
        '<li>\n<a class="row" href="%s" title="%s">\n%s\n'
        '<span class="cbody"><span class="rn">%s</span>'
        '<span class="cfoot"><span class="mark"></span></span></span></a></li>'
        % (href, name, cover, name)
    )
out.append("</ul>")
s = s[:m.start()] + "\n".join(out) + s[m.end():]
P.write_text(s, encoding="utf-8")
print("rewritten ->", P, "items:", len(items))
