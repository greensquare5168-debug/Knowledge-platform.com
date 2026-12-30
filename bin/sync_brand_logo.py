#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_brand_logo.py — 品牌頁 logo 同步器（孝瓏 2026-12-30）

孝瓏原話：「品牌頁標題上方還要加品牌 logo，跟音樂圖書館的品牌封面一樣，裡外封面圖片要同步」

規則：
  · 來源（外）：music/library/index.html 的品牌卡片 <span class="cover logo"><img src="../../assets/brands/X">
  · 目標（裏）：music/library/<BRAND>/index.html 在 <div class="album-card"> 內、<h1> 之前放
      <div class="brandlogo"><img src="../../../assets/brands/X" alt="品牌名"></div>
  · 兩邊一定同一張圖（檔名一樣 → 同步器每次以卡片那張為準覆寫品牌頁）

用法：
    python3 bin/sync_brand_logo.py            # 預覽
    python3 bin/sync_brand_logo.py --apply
    python3 bin/sync_brand_logo.py --check    # 有要修 → exit 1
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safe_html import safe_write

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LIB = os.path.join(ROOT, 'music', 'library')
IDX = os.path.join(LIB, 'index.html')


def read_cards():
    """回傳 {brand_dir: (logo_src_from_lib_index, name)}"""
    s = open(IDX, encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'<a class="row" href="([^"]+)"[^>]*>(.*?)</a>', s, re.S):
        b = m.group(1).strip('/')
        blk = m.group(2)
        img = re.search(r'<span class="cover logo">\s*<img src="([^"]+)"[^>]*alt="([^"]*)"', blk, re.S)
        if img:
            out[b] = (img.group(1), img.group(2))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    cards = read_cards()
    pages = 0
    changed = 0
    samples = []
    for b, (src, name) in sorted(cards.items()):
        p = os.path.join(LIB, b, 'index.html')
        if not os.path.exists(p):
            continue
        pages += 1
        s = open(p, encoding='utf-8').read()
        rel = src.replace('../../assets/', '../../../assets/', 1)
        want = '<div class="brandlogo"><img src="%s" alt="%s"></div>' % (rel, name)
        m = re.search(r'<div class="album-card">\s*(?:<div class="brandlogo">.*?</div>\s*)?<h1>', s, re.S)
        if not m:
            continue
        # 已正確？
        cur = re.search(r'<div class="brandlogo">.*?</div>', s)
        if cur and cur.group(0) == want:
            continue
        if cur:
            ns = s[:cur.start()] + want + s[cur.end():]
        else:
            i = s.find('<div class="album-card">')
            j = s.find('<h1>', i)
            if i < 0 or j < 0:
                continue
            ns = s[:j] + want + s[j:]
        changed += 1
        if len(samples) < 5:
            samples.append(b)
        if args.apply:
            safe_write(p, ns)
    print('模式: %s' % ('APPLY' if (args.apply and not args.check) else 'CHECK'))
    print('品牌頁 %d｜需修 %d' % (pages, changed))
    for x in samples:
        print('  例:', x)
    if args.check and changed:
        sys.exit(1)


if __name__ == '__main__':
    main()
