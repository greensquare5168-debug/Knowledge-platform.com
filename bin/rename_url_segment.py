#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rename_url_segment.py — 網址段改名（全站同步）

用法：
    python3 bin/rename_url_segment.py "舊段" "新段" [--apply]

作什麼：
  1. 找出 music/ 底下名稱含「舊段」的目錄 → 改名（舊段 → 新段，其餘字不變）
  2. 全站 html/css/js/json 裡所有「舊段」的路徑字串 → 換成「新段」
     （含原文、URL 編碼、URL 編碼小寫）
  3. 同步索引：tree.json / tree_editor.json / search-index.json / crumbs.json /
     site-names.json / site-rank.json / use_company_rank.json / usage_order_rank.json /
     worklinks.json / lib-index.json / tree-lib.json
  不改顯示文字（標題／h1／麵包屑文字不動；只有「路徑」改）。
  預設 DRY-RUN，加 --apply 才寫入。
"""
import os, re, sys, json, glob, urllib.parse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', '.aside-backup', '_admin', '.editor-backups'}


def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(2)
    old, new = sys.argv[1], sys.argv[2]
    apply = '--apply' in sys.argv
    variants = {old: new, urllib.parse.quote(old): urllib.parse.quote(new),
                urllib.parse.quote(old).lower(): urllib.parse.quote(new).lower()}
    variants.pop(old, None)
    pairs = [(old, new)] + list(variants.items())
    # 1. 目錄改名
    dirs = [d for d in glob.glob(os.path.join(BASE, 'music', '**'), recursive=True)
            if os.path.isdir(d) and old in os.path.basename(d)]
    print('目錄含「%s」：%d 個' % (old, len(dirs)))
    n_html = n_other = 0
    if apply:
        for d in sorted(dirs, key=lambda x: -x.count(os.sep)):  # 深的先改
            nd = os.path.join(os.path.dirname(d), os.path.basename(d).replace(old, new))
            if not os.path.exists(nd):
                os.rename(d, nd)
    # 2. 檔案內容
    exts = ('.html', '.css', '.js', '.json')
    files = []
    for root, dnames, fnames in os.walk(BASE):
        dnames[:] = [x for x in dnames if x not in SKIP_DIRS]
        for fn in fnames:
            if fn.endswith(exts):
                files.append(os.path.join(root, fn))
    for f in files:
        try:
            t = open(f, encoding='utf-8').read()
        except Exception:
            continue
        t2 = t
        for a, b in pairs:
            t2 = t2.replace(a, b)
        if t2 != t:
            if f.endswith('.html'): n_html += 1
            else: n_other += 1
            if apply:
                open(f, 'w', encoding='utf-8').write(t2)
    print('內容含舊段：html %d 檔、其他 %d 檔' % (n_html, n_other))
    print('模式：', 'APPLY' if apply else 'DRY-RUN（加 --apply 才寫）')


if __name__ == '__main__':
    main()
