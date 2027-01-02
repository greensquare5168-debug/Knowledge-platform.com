#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""使用公司頁卡片型別（孝瓏 2027-01-02 12:15：「使用公司的卡片和音樂圖書館的文字卡片類型要分開」）

music/company 底下的 `<ul class="albumlist cards">` → 加上 `ccards` class（`.albumlist.cards.ccards`），
用獨立的 CSS（封面滿版 + 標題一行），不吃音樂圖書館卡片的留白／編號樣式。
用法：python3 bin/sync_company_cards.py [--apply]
"""
import argparse
import pathlib

ROOT = '/home/jasonlin/clawd/projects/罐頭音樂/網站demo2'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    n = 0
    for p in pathlib.Path(ROOT, 'music/company').rglob('index.html'):
        s = p.read_text(encoding='utf-8')
        if 'albumlist cards' not in s or 'albumlist cards ccards' in s:
            continue
        n += 1
        if a.apply:
            p.write_text(s.replace('albumlist cards', 'albumlist cards ccards'), encoding='utf-8')
    print('使用公司卡片頁需要加 ccards：%d' % n)


if __name__ == '__main__':
    main()
