#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_card_names.py — 專輯卡片「名稱」去編號同步器（孝瓏 2026-12-30）

孝瓏原話：「名稱多了編號，加入同步器，編號只能出現在卡片左上角，名稱裡不出現」

規則：
  · 品牌頁／專輯列表的卡片列 <li><a class="row">：
    左上角 codechip（例 ATMOS-175）＝編號唯一顯示的地方
    卡片名稱 .rn（含 tooltip title）不可以再帶編號
    例：<span class="rn">ATMOS-175 Ancient Civilisations</span>
      → <span class="rn">Ancient Civilisations</span>
        （<span class="rnsub">作者</span> 保留）
  · 不動：麵包屑、<title>、.albumcode、lib-index/tree 的 n（那些是頁面全名/索引，本就不是卡片名稱）

用法：
    python3 bin/sync_card_names.py            # 預覽（列出要修的列）
    python3 bin/sync_card_names.py --apply    # 寫入（走 safe_html 驗證）
    python3 bin/sync_card_names.py --check    # 有要修 → exit 1
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safe_html import safe_write

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MUSIC = os.path.join(ROOT, 'music')

CODE_RE = r'[A-Z][A-Z0-9]*-\d+'


def strip_in_block(blk):
    """回傳 (新區塊, 改了什麼)"""
    changes = []
    m = re.search(r'(<span class="rn">)\s*(' + CODE_RE + r')\s+', blk)
    if m:
        changes.append('rn:' + m.group(2))
        blk = blk[:m.start()] + m.group(1) + blk[m.end():]
    m = re.search(r'(title=")\s*(' + CODE_RE + r')\s+', blk)
    if m:
        changes.append('title:' + m.group(2))
        blk = blk[:m.start()] + m.group(1) + blk[m.end():]
    return blk, changes


def process(path, apply=False):
    s = open(path, encoding='utf-8').read()
    out = []
    pos = 0
    changed = []
    for m in re.finditer(r'<li><a class="row"[^>]*>.*?</a></li>', s, re.S):
        newblk, ch = strip_in_block(m.group(0))
        if ch:
            changed.append((ch, m.group(0)[:120]))
            out.append(s[pos:m.start()])
            out.append(newblk)
            pos = m.end()
    if not changed:
        return []
    out.append(s[pos:])
    ns = ''.join(out)
    if apply and ns != s:
        safe_write(path, ns)
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    total_pages = 0
    total_rows = 0
    samples = []
    for dp, dn, fs in os.walk(MUSIC):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        s = open(p, encoding='utf-8', errors='ignore').read()
        if os.path.relpath(p, MUSIC).count(os.sep) != 1:
            continue   # 只處理品牌頁 music/library/<BRAND>/index.html；專輯頁/曲目頁不動
        ch = process(p, apply=args.apply)
        if ch:
            total_pages += 1
            total_rows += len(ch)
            if len(samples) < 5:
                samples.append((os.path.relpath(p, ROOT), ch[0][0]))
    mode = 'APPLY' if (args.apply and not args.check) else 'CHECK'
    print('模式: %s' % mode)
    print('卡片名稱帶編號：頁 %d／列 %d' % (total_pages, total_rows))
    for s in samples:
        print('  例:', s)
    if args.check and total_rows:
        sys.exit(1)


if __name__ == '__main__':
    main()
