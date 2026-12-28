#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_yt_no_srccap.py — 有 YouTube 影片框的頁面，不顯示「來源網站：… 前往網站 ↗」字卡
（孝瓏 2026-12-27 19:55：「有了YT就不需要「來源網站：www.ofiii.com 前往網站 ↗」」）

規則（2026-12-28 09:37 孝瓏更新）：
  頁面內有 .ytframe → 移除本頁**兩種** <div class="srccap"> 字卡：
    ①「來源網站：… 前往網站 ↗」
    ②「YouTube：… 前往 YouTube ↗」（窗口本身就有前往功能了 → 孝瓏 2026-12-28：「「前往 YouTube ↗」也不要了」）
      沒有 .ytframe（來源網站視窗 srcframe/srcwin）→ 保留不動。
用法：python3 bin/sync_yt_no_srccap.py [--apply] [--check]
"""
import os, re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
SITE = HERE.parent
sys.path.insert(0, str(HERE))
from safe_html import safe_write

CAP_RE = re.compile(r'\n?<div class="srccap">[\s\S]*?</div>')
# 2026-12-27 23:18 孝瓏：「有YT時就不需要前往網站按鈕」→ 刪「來源網站：…」
# 2026-12-28 09:37 孝瓏：「「前往 YouTube ↗」也不要了，因為窗口就有前往功能了」→ 連 YouTube 那張也刪
SRC_CAP_RE = re.compile(r'\n?<div class="srccap">(?:(?!</div>)[\s\S])*?前往網站[\s\S]*?</div>')
YT_CAP_RE = re.compile(r'\n?<div class="srccap">\s*YouTube[\s\S]*?</div>')
# 2026-12-28 12:10 孝瓏：「有了YT視窗就不用官網視窗了」
#   → 有 .ytframe 的頁面，官網視窗 srcframe/srcwin 整個移除（連 frame 本身）
SRCFRAME_RE = re.compile(r'\n?<div class="(?:srcframe|srcwin)"[^>]*?(?:data-src|src)="[^"]*"[^>]*>\s*</div>')


def main():
    apply = '--apply' in sys.argv
    check = '--check' in sys.argv
    tot = files = 0
    for p in sorted((SITE / 'music').rglob('index.html')):
        h = p.read_text(encoding='utf-8')
        if 'ytframe' not in h:
            continue
        new, n1 = SRC_CAP_RE.subn('', h, count=1)
        new, n2 = YT_CAP_RE.subn('', new, count=1)
        new, n3 = SRCFRAME_RE.subn('', new, count=1)
        n = n1 + n2 + n3
        if n:
            tot += n
            files += 1
            if apply:
                safe_write(str(p), new, tag_tolerance=0.0, min_ratio=0.3)
            print(('APPLIED' if apply else 'TODO'), os.path.relpath(p, SITE), n)
    print(f'有 YT 框 → 移除來源網站／前往 YouTube 字卡：{"已套用" if apply else "待改"} {tot} 處 / {files} 頁')
    if check and tot:
        sys.exit(1)


if __name__ == '__main__':
    main()
