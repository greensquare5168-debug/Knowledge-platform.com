#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_unit_gaps.py — YOYO FUN輕鬆／黑蕉FUN輕鬆：大標（.unit）與下一個標題之間不要空行
（孝瓏 2026-12-27 19:53：「這兩個中間不需空行」— 小籠包VS漢堡包 ／ 臘味飯的由來）

規則：<div class="unit" …>（大標，無 .sm）後面緊接的 <div class="blankline">&nbsp;</div>
      → 刪掉，只留換行。大標之後若是曲目 li 或其他結構不動。
用法：python3 bin/sync_unit_gaps.py [--apply] [--check]
"""
import os, re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
SITE = HERE.parent
sys.path.insert(0, str(HERE))
from sync_fun_easy_classes import pages
from safe_html import safe_write

PAT = re.compile(r'(<div class="unit" data-label="[^"]*"[^>]*>[^<]*</div>)\s*<div class="blankline">&nbsp;</div>\s*(?=<div class="unit)')


def fix(html):
    return PAT.subn(lambda m: m.group(1) + '\n', html)


def main():
    apply = '--apply' in sys.argv
    check = '--check' in sys.argv
    tot = files = 0
    for p in pages():
        h = open(p, encoding='utf-8').read()
        new, n = fix(h)
        if n:
            tot += n; files += 1
            if apply:
                safe_write(p, new, tag_tolerance=0.0, min_ratio=0.3)
            if check or not apply:
                print('  ', os.path.relpath(p, SITE), n)
    print(f'大標後空行移除：{"已套用" if apply else "待改"} {tot} 處 / {files} 頁')
    if check and tot:
        sys.exit(1)


if __name__ == '__main__':
    main()
