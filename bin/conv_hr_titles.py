#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conv_hr_titles.py — 把「橫線標題」轉成「小標題框（.unit.sm）」

2026-12-11 20:19 孝瓏：「全站所有橫線標題都改成小標題框」

橫線標題長相（作品頁）：
    <li class="r-intro"><span class="role">片頭曲</span><div style="border-top:2px solid #8fa3bd;margin:2px -2px 2px"></div><a ...>曲名</a>…

轉成小標題框（與 .unit.sm 一致）：
    <li class="r-intro"><div class="unit sm" data-label="片頭曲">片頭曲</div><a ...>曲名</a>…

原則：
  1. 只動 `<span class="role">X</span><div style="border-top:2px solid #8fa3bd…"></div>` 這一組
  2. 保留原本的 li class（r-intro / r-outro / 空），不動後面的曲目內容
  3. `<span class="role" style="...">` 這種帶 style 的也吃（謎謎遊戲島「大過關畫面」）
  3b. 標題文字放在 data-label 與內容中（讓既有 .unit.sm 樣式套上：16px 細框白底）
  4. 走 safe_html 安全寫檔
  5. 先 --dry-run 預覽，再 --apply

用法：
    python3 bin/conv_hr_titles.py --dry-run
    python3 bin/conv_hr_titles.py --apply
    python3 bin/conv_hr_titles.py --apply --show 料理甜甜圈
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safe_html import safe_write  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'library-music-lab')

PAT = re.compile(
    r'<span class="role"(?: style="[^"]*")?>([^<]*)</span>'
    r'<div style="border-top:2px solid #8fa3bd[^"]*"[^>]*></div>'
)


def conv(html):
    return PAT.sub(lambda m: f'<div class="unit sm" data-label="{m.group(1)}">{m.group(1)}</div>', html)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--show', default=None, help='只看含此字串的路徑')
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(SITE, '**', 'index.html'), recursive=True))
    if args.show:
        files = [f for f in files if args.show in f]

    total_pages = 0
    total_hits = 0
    written = 0
    errors = []

    for f in files:
        try:
            s = open(f, encoding='utf-8').read()
        except Exception as e:
            errors.append((f, f'read: {e}'))
            continue
        n = len(PAT.findall(s))
        if not n:
            continue
        total_pages += 1
        total_hits += n
        if not args.apply:
            continue
        new = conv(s)
        n2 = len(PAT.findall(new))
        if n2 != 0:
            errors.append((f, f'仍有 {n2} 條未轉'))
            continue
        try:
            safe_write(f, new)
            written += 1
        except Exception as e:
            errors.append((f, f'write: {e}'))

    print(f'含橫線標題頁面：{total_pages}　橫線總數：{total_hits}')
    if args.apply:
        print(f'已寫入：{written} 頁')
    if errors:
        print(f'⚠️ 錯誤 {len(errors)} 筆（前 10）:')
        for f, e in errors[:10]:
            print('  ', os.path.relpath(f, SITE)[:70], e)


if __name__ == '__main__':
    main()
