#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_badge_style.py — 來源徽章（srcb）內 img 樣式統一（孝瓏 2027-01-01）

需求：「YT 徽章和其他站的不一樣，加入同步器，什麼網站就用什麼徽章，同個網站徽章固定用什麼樣子」

規則：
  1. 徽章「用哪張圖」由 sync_src_badges.py 決定（來源網站 → 固定徽章圖）。
  2. 同一張徽章圖的樣式全站固定：以全站該徽章圖出現最多的 style 為正本，
     其他頁面的 srcb img style 一律改成那個（例：eum-euro.png = max-width:43px、max-height:20px）。

用法：
  python3 bin/sync_badge_style.py --check   # 檢查（有差異 exit 1）
  python3 bin/sync_badge_style.py --apply   # 寫入（走 safe_html）
"""
import argparse
import collections
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from safe_html import safe_write  # noqa: E402

SRCB = re.compile(
    r'(<span class="srcb"[^>]*>(?:(?!</span></span>).)*?<img\b[^>]*?\bsrc="([^"]*assets/([^"?]+))(?:\?[^"]*)?"[^>]*?\bstyle=")([^"]*)(")',
    re.S)

DEFAULT_STYLE = 'display:block;max-width:26px;max-height:22px;width:auto;height:auto'


def canon_styles():
    """全站每張徽章圖出現最多的 style（去 query 後以檔名統計）"""
    cnt = collections.defaultdict(collections.Counter)
    for f in glob.glob(os.path.join(SITE, 'music', '**', 'index.html'), recursive=True):
        try:
            t = open(f, encoding='utf-8').read()
        except Exception:
            continue
        if 'class="srcb"' not in t:
            continue
        for m in SRCB.finditer(t):
            cnt[m.group(3)][m.group(4)] += 1
    return {k: c.most_common(1)[0][0] for k, c in cnt.items() if c}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    canon = canon_styles()
    total = 0
    files = 0
    samples = []
    for f in glob.glob(os.path.join(SITE, 'music', '**', 'index.html'), recursive=True):
        try:
            t = open(f, encoding='utf-8').read()
        except Exception:
            continue
        if 'class="srcb"' not in t:
            continue

        n = 0

        def rep(m):
            nonlocal n
            want = canon.get(m.group(3)) or DEFAULT_STYLE
            if m.group(4) != want:
                n += 1
                return m.group(1) + want + m.group(5)
            return m.group(0)

        nt = SRCB.sub(rep, t)
        if n:
            total += n
            files += 1
            if len(samples) < 10:
                samples.append((os.path.relpath(f, SITE), n))
            if args.apply:
                safe_write(f, nt)
    print('徽章樣式需統一：%d 筆 / %d 頁' % (total, files))
    for s in samples:
        print('  -', s[0], s[1])
    if args.check and total:
        sys.exit(1)


if __name__ == '__main__':
    main()
