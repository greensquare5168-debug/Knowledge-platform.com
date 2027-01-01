#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fix_stray_gt.py — 清掉卡片裡多餘的 '>' 字元（孝瓏 2027-01-01「出現大於號，請修正」）

現象：品牌頁專輯卡片來源徽章後面多一個 '>'：</span></span>><span class="mark">
成因：卡片克隆/徽章同步時字串拼接多了一個 '>'。
本檔全站掃 music/**/index.html：把 '</span></span>><span' → '</span></span><span'。

用法：python3 bin/fix_stray_gt.py [--apply]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from safe_html import safe_write

BAD = '</span></span>><span'
GOOD = '</span></span><span'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    n_files = n_hits = 0
    for dp, ds, fs in os.walk(os.path.join(SITE, 'music')):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        s = open(p, encoding='utf-8').read()
        if BAD in s:
            n_files += 1
            n_hits += s.count(BAD)
            if a.apply:
                safe_write(p, s.replace(BAD, GOOD))
            else:
                print('  -', os.path.relpath(p, SITE))
    print('多餘 >：%d 頁 %d 處%s' % (n_files, n_hits, '（已修）' if a.apply else ''))
    if not a.apply and n_files:
        sys.exit(1)


if __name__ == '__main__':
    main()
