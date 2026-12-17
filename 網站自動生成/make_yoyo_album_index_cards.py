#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YOYO點點名專輯 index 頁：改成「一格一格方框」（比照其他專輯頁 albumlist cards）
2026-11-29 孝瓏：「YOYO點點名專輯那頁也要變成一格一格方框」
"""
import re
from pathlib import Path

P = (Path.home() / "clawd/projects/罐頭音樂/_site/library-music-lab/yoyotv/yoyo點點名"
     / "yoyo點點名專輯/index.html")
COVER = "../../../../assets/covers/yoyo-albums/yoyo-album{}.jpg"

s = P.read_text(encoding="utf-8")
if 'albumlist cards' in s:
    print("skip (already cards)")
    raise SystemExit

m = re.search(r'<ul class="albumlist">(.*?)</ul>', s, re.S)
assert m, "albumlist not found"
items = re.findall(r'<li><a class="row" href="([^"]+)"><span class="rn">([^<]+)</span>', m.group(1))
assert len(items) == 5, items

out = ['<ul class="albumlist cards">']
for n, (href, name) in enumerate(items, 1):
    num, _, sub = name.partition(" - ")
    out.append(
        '<li>\n<a class="row" href="%s" title="%s">\n'
        '<span class="cover" style="background-image:url(\'%s\')"></span>\n'
        '<span class="cbody"><span class="rn">%s</span>'
        '<span class="cfoot"><span class="mark" title="有"></span></span></span></a></li>'
        % (href, name, COVER.format(n), name)
    )
out.append("</ul>")
s = s[:m.start()] + "\n".join(out) + s[m.end():]
s = s.replace("style-20261117.css?v=", "style-20261117.css?v=")
P.write_text(s, encoding="utf-8")
print("rewritten ->", P)
