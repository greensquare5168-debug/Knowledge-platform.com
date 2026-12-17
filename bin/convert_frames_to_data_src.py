#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""曲目視窗改「共用」：把頁面上的 iframe 標籤搬進 frame_loader.js
    每頁只留 <div class="ytframe" data-src="…"></div> / <div class="srcframe" data-src="…"></div>
  （2026-12-15 孝瓏：「不是統一，是 yt 與非 yt 窗口各自共用同一個，除了網址不同，像頁眉和麵包屑導航全站共用」）
  → 全站視窗 HTML 只剩一種寫法（標籤由 app.js/frame_loader 產生），以後改造型只改 style.css。
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
LIB = 'library-music-lab'

# <div class="ytframe"></div> 裡面是 iframe
YT_RE = re.compile(r'<div class="ytframe"[^>]*>\s*<iframe[^>]*src="([^"]+)"[^>]*>\s*</iframe>\s*</div>')
SRC_RE = re.compile(r'<div class="srcframe"[^>]*>\s*<iframe[^>]*src="([^"]+)"[^>]*>\s*</iframe>\s*</div>')
SRC_OLD = re.compile(r'<div class="srcframe"[^>]*>.*?</div>', re.S)

def conv(h):
    n = 0
    def r1(m):
        nonlocal n; n += 1
        return '<div class="ytframe" data-src="%s"></div>' % m.group(1)
    h2 = YT_RE.sub(r1, h)
    def r2(m):
        nonlocal n; n += 1
        return '<div class="srcframe" data-src="%s"></div>' % m.group(1)
    h3 = SRC_RE.sub(r2, h2)
    return h3, n

def main():
    a = sys.argv[1:] or []
    apply = '--apply' in a
    tot = 0; files = 0; left = []
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs: continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if 'ytframe' not in h and 'srcframe' not in h: continue
        h2, n = conv(h)
        if n:
            tot += n; files += 1
            if apply:
                open(p, 'w', encoding='utf-8').write(h2)
        # 檢查有沒有殘留（視窗還是舊格式）
        if 'ytframe' in h2 or 'srcframe' in h2:
            for m in re.finditer(r'<div class="(ytframe|srcframe)"[^>]*>([\s\S]{0,200})', h2):
                if '<iframe' in m.group(2):
                    left.append((p, m.group(0)[:160]))
    print('converted', tot, 'files', files, 'left', len(left))
    for x in left[:10]: print('  LEFT', x)

if __name__ == '__main__':
    main()
