#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_card_badge.py — 品牌頁專輯卡片缺徽章 → 從專輯頁補回（孝瓏 2026-12-21 10:09「卡片上還是沒有徽章」）

做法：
  卡片（<li><a class="row"> … <span class="cfoot"><span></span> …）左側空佔位 →
  點連結找到專輯頁（music/library/<BRAND>/<CODE>/index.html）→ 取該頁第一列 <span class="srcb"> 整塊
  → 把 img 相對路徑改算成品牌頁的深度 → 填回空佔位。

只動「空佔位」，已有 srcb 的不動（避免蓋掉人工指定）。
用法：
  python3 bin/sync_card_badge.py --check
  python3 bin/sync_card_badge.py --apply
"""
import os, re, sys, argparse, glob

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from safe_html import safe_write

SITE_PREFIX = '/Knowledge-platform.com/'


def srcb_block(html):
    i = html.find('<span class="srcb"')
    if i < 0:
        return None
    d = 0
    for m in re.finditer(r'<(/?)span', html[i:]):
        d += -1 if m.group(1) else 1
        if d == 0:
            return html[i:i + m.end()]
    return None


def fix_li(li, page_dir, rootp):
    """回 (new_li, why)"""
    if 'class="srcb"' in li:
        return li, None
    if 'class="cfoot"' not in li or '<span></span>' not in li:
        return li, None
    if 'class="cover logo"' in li:
        return li, None
    m = re.search(r'<a class="row" href="([^"]+)"', li)
    if not m:
        return li, None
    href = m.group(1).split('#')[0].split('?')[0]
    if href.startswith(SITE_PREFIX):
        rel = href[len(SITE_PREFIX):]
    elif href.startswith('/'):
        rel = href.lstrip('/')
    else:
        rel = os.path.normpath(os.path.join(page_dir, href))
    rel = rel.strip('/')
    ap = os.path.join(SITE, rel, 'index.html')
    if not os.path.isfile(ap):
        return li, None
    ah = open(ap, encoding='utf-8', errors='ignore').read()
    blk = srcb_block(ah)
    if not blk:
        return li, None
    #  album page → brand page depth: rewrite img src relative prefixes
    a_depth = rel.count('/') + 2          # number of ../ for album page (music/.../index.html)
    # compute page prefix from actual page rel
    brand_rel = os.path.relpath(page_dir, SITE)
    b_prefix = '../' * (brand_rel.count(os.sep) + 1)
    blk2 = re.sub(r'src="((?:\.\./)+)(assets/[^"]+)"', lambda mm: 'src="%s%s"' % (b_prefix, mm.group(2)), blk)
    if blk2 == blk:
        return li, None
    return li.replace('<span></span>', blk2, 1), 'fill-srcb'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--root', default='music')
    a = ap.parse_args()
    os.chdir(SITE)
    n = 0
    files = 0
    for p in sorted(glob.glob(os.path.join(a.root, '**', 'index.html'), recursive=True)):
        h = open(p, encoding='utf-8').read()
        if 'albumlist cards' not in h:
            continue
        page_dir = os.path.dirname(p)
        if os.path.normpath(p) == os.path.join('music', 'library', 'index.html'):
            continue
        rootp = '../' * (os.path.relpath(page_dir, SITE).count(os.sep) + 1)
        parts = []; last = 0; hit = 0
        for m in re.finditer(r'<li>.*?</li>', h, re.S):
            new, why = fix_li(m.group(0), page_dir, rootp)
            if why:
                hit += 1
                parts.append(h[last:m.start()]); parts.append(new); last = m.end()
                if a.check:
                    print('  ', why, p, m.group(0)[:80].replace('\n', ' '))
        if hit:
            parts.append(h[last:])
            nh = ''.join(parts)
            files += 1; n += hit
            if a.apply and nh != h:
                safe_write(p, nh)
    print(('check' if a.check else 'apply'), 'rows', n, 'files', files)


if __name__ == '__main__':
    main()
