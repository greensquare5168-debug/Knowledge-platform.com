#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""叭噗ABC：把 25 支「獨立曲目影片」（YOYOTV 官方播放清單）建成子頁，
並把 叭噗ABC/index.html 由單一頁改成清單（比照 魔法ABC）。
資料來源：https://www.youtube.com/playlist?list=PLWvhgn6FrWxEO6j_2rKS5UpsJsqimlIq1
"""
import re, json, urllib.parse
from pathlib import Path

SITE = Path.home() / "clawd/projects/罐頭音樂/_site"
BASE = SITE / "library-music-lab/yoyotv/yoyo點點名/yoyo點點名-叭噗abc"
IDX = BASE / "index.html"
UP = "../../../../"

ITEMS = [
 ("MQM4PYYzD1I", "一起和叭噗學A的單字"), ("LHtHVKfn1dE", "一起和蘿西學B的單字"),
 ("qKRdoiXbLZA", "一起和叭噗學C的單字"), ("0t6jfepOW7U", "一起和叭噗學D的單字"),
 ("AGe2aiPqID0", "一起和叭噗學E的單字"), ("8kE6fxwR4hw", "一起和蘿西學F的單字"),
 ("x5ceDBq1nMI", "一起和叭噗學G的單字"), ("VQFP0kTCcxQ", "一起和叭噗學H的單字"),
 ("IKN0qzy1VOE", "一起和蘿西學I的單字"), ("RCB9PKBBYrA", "一起和蘿西學J的單字"),
 ("QCtNoI0hKag", "一起和叭噗學K的單字"), ("b7HpLOuKzew", "一起和蘿西學L的單字"),
 ("d3h_JiQghKU", "一起和叭噗學M的單字"), ("WDn9qeXhG_4", "一起和蘿西學N的單字"),
 ("Y-TwuCqMPwE", "一起和叭噗學O的單字"), ("LKSfhElKcRA", "一起和蘿西學P的單字"),
 ("Xcjw5I6mq5Q", "一起和叭噗學Q的單字"), ("oTs1o7hKHMY", "一起和蘿西學R的單字"),
 ("rQZ2b0Yj5Qg", "一起和叭噗學S的單字"), ("4nUvRHhjZmE", "一起和叭噗學U的單字"),
 ("jAnkmDwnyyo", "一起和蘿西學V的單字"), ("00hiU_4Gsq4", "一起和叭噗學W的單字"),
 ("48UznE9TxIs", "一起和蘿西學X的單字"), ("QRj1HLjXq-g", "一起和叭噗學Y的單字"),
 ("U3osGllce1o", "一起和叭噗學Z的單字"),
]

s = IDX.read_text(encoding="utf-8")
head, tail = s.split('<div class="content">', 1)          # 保留 head（含側欄）
head = head + '<div class="content">'

def label(i, t):
    return "叭噗ABC_%s" % t

rows = []
for vid, t in ITEMS:
    slug = "yoyo點點名-叭噗abc-" + t
    enc = urllib.parse.quote(slug)
    rows.append(
        '<li><a class="row" href="./%s/"><span class="rn">%s</span>'
        '<span class="muted"></span>'
        '<span class="ytbadge" aria-hidden="true">▶</span>'
        '<span class="go" style="display:inline-flex;align-items:center;justify-content:center;height:18px;line-height:1;transform:translateY(0.5px)">›</span>'
        '</a></li>' % (enc, label(0, t)))

newidx = (head + '<div class="album-card"><h1>YOYO點點名 叭噗ABC</h1>'
          '<ul class="albumlist">\n' + "\n".join(rows) + "\n</ul></div></div></div>\n"
          + tail.split('</main>')[0].split('</body>')[0].split('</main>')[0]
          + '</main>\n' + '</body></html>\n')

# 用原檔尾端（script 區）確保完整
tail_ok = tail[tail.rindex('</div></div></div>'):] if '</div></div></div>' in tail else ''
newidx = (head + '<div class="album-card"><h1>YOYO點點名 叭噗ABC</h1>'
          '<ul class="albumlist">\n' + "\n".join(rows) + "\n</ul></div></div></div>\n"
          + tail_ok.lstrip('</div></div></div>').lstrip('\n'))

IDX.write_text(newidx, encoding="utf-8")

# 子頁
tpl = s  # 以原曲目頁當樣板（有標題/Bouncy Traveler，後面覆寫 content）
for vid, t in ITEMS:
    slug = "yoyo點點名-叭噗abc-" + t
    d = BASE / slug
    d.mkdir(parents=True, exist_ok=True)
    h = s.split('<div class="content">')[0] + '<div class="content">'
    h = h.replace('<title>YOYO點點名 叭噗ABC｜圖書館音樂研究所</title>',
                  '<title>%s｜圖書館音樂研究所</title>' % ("YOYO點點名 叭噗ABC " + t))
    # crumb 多一層
    h = h.replace('href="../../../../', 'href="../../../../../')
    h = h.replace('src="../../../../', 'src="../../../../../')
    body = (
        '<div class="album-card"><h1>YOYO點點名 叭噗ABC %s</h1>'
        '<ul class="entries">'
        '<li><a href="https://www.youtube.com/watch?v=%s" target="_blank" rel="noopener">叭噗ABC_%s</a></li>'
        '</ul></div></div></div>\n</main>\n'
        '<script src="../../../../../../supabase-config.js"></script>'
        '<script src="../../../../../../app.js?v=20261129e"></script>\n</body></html>\n'
    ) % (t, vid, t)
    (d / "index.html").write_text(h + body, encoding="utf-8")

print("index 改成清單，子頁", len(ITEMS), "個")
