#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_units.py — 全站「大標題框／小標題框」統一同步器

2026-12-11 20:37 孝瓏定案：
  ① 大框（.unit）和小框（.unit.sm）都用「同一種格式」
  ② 有顏色的大小框，全站改成「灰框白底」——不要有顏色了
  ③ 文字、大框、小框「各自的大小」保持不變（只統一框的外觀，不動字級/內距節奏）

統一後外觀（灰框白底）：
    邊框 2px solid #8fa3bd（灰藍，全站既有框線色）
    底色 #ffffff
    圓角 9px
    文字色 #2b3648
    大框 font-size 22px / padding 8px 14px / line-height 1.3
    小框 font-size 16px / padding 4px 14px / line-height 1.4

做法：
  - 只清掉「顏色類」inline style（background / color / box-shadow / text-shadow /
    -webkit-text-stroke / paint-order / border / border-radius / filter）
  - 「尺寸類」inline style（font-size / padding / line-height / min-height）保留
  - 橫線型（.unit.ad 或 border-bottom 樣式）→ 改成小框格式
  - 走 safe_html 安全寫檔；--dry-run 預覽、--apply 實際寫入

用法：
    python3 bin/sync_units.py                 # 預覽
    python3 bin/sync_units.py --apply         # 實際寫入
    python3 bin/sync_units.py --apply --show 巧連智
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

UNIT_RE = re.compile(r'<div class="(unit(?: ad| sm)?)"([^>]*)>', re.S)

COLOR_PROPS = (
    'background', 'background-color', 'background-image',
    'color', 'box-shadow', 'text-shadow',
    '-webkit-text-stroke', 'text-stroke', 'paint-order',
    'border', 'border-top', 'border-bottom', 'border-left', 'border-right',
    'border-color', 'border-width', 'border-style', 'border-radius',
    'filter', 'opacity', 'mix-blend-mode',
)

SIZE_PROPS = ('font-size', 'padding', 'padding-top', 'padding-bottom',
              'padding-left', 'padding-right', 'line-height', 'min-height',
              'max-height', 'height', 'font-weight', 'display',
              'align-items', 'box-sizing')


def split_decls(style):
    """把 inline style 拆成 [(prop, value, important)]，保留原順序"""
    out = []
    for part in style.split(';'):
        part = part.strip()
        if not part or ':' not in part:
            continue
        prop, val = part.split(':', 1)
        prop = prop.strip().lower()
        val = val.strip()
        imp = False
        if val.lower().endswith('!important'):
            val = val[:-len('!important')].strip()
            imp = True
        out.append([prop, val, imp])
    return out


def clean_style(style, keep_only_size=False):
    """清掉顏色類宣告，保留尺寸類"""
    decls = split_decls(style)
    kept = []
    seen = set()
    for prop, val, imp in decls:
        base = prop.replace('-webkit-', '')
        if base in COLOR_PROPS or prop in COLOR_PROPS:
            continue
        if keep_only_size and base not in SIZE_PROPS and prop not in SIZE_PROPS:
            continue
        if prop in seen:
            continue
        seen.add(prop)
        kept.append(f'{prop}:{val}{" !important" if imp else ""}')
    return ';'.join(kept)


def transform(html):
    """回傳 (新html, 變更數)"""
    changed = [0]

    def repl(m):
        cls, attrs = m.group(1), m.group(2)
        mst = re.search(r'style="([^"]*)"', attrs)
        if not mst:
            return m.group(0)
        style = mst.group(1)
        new_style = clean_style(style)
        is_ad = cls == 'unit ad'
        new_cls = 'unit sm' if is_ad else cls
        if new_style != style or is_ad:
            changed[0] += 1
        if new_style:
            new_attrs = attrs[:mst.start()] + f'style="{new_style}"' + attrs[mst.end():]
        else:
            new_attrs = attrs[:mst.start()] + attrs[mst.end():]
            new_attrs = new_attrs.replace('  ', ' ').rstrip()
        return f'<div class="{new_cls}"{new_attrs}>'

    out = UNIT_RE.sub(repl, html)
    return out, changed[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--show', default=None)
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(SITE, '**', 'index.html'), recursive=True))
    if args.show:
        files = [f for f in files if args.show in f]

    pages = hits = written = 0
    errors = []
    for f in files:
        try:
            s = open(f, encoding='utf-8').read()
        except Exception as e:
            errors.append((f, f'read: {e}'))
            continue
        new, n = transform(s)
        if n == 0:
            continue
        pages += 1
        hits += n
        if not args.apply:
            continue
        try:
            safe_write(f, new)
            written += 1
        except Exception as e:
            errors.append((f, f'write: {e}'))

    print(f'需調整頁面：{pages}　框數：{hits}')
    if args.apply:
        print(f'已寫入：{written} 頁')
    if errors:
        print(f'⚠️ 錯誤 {len(errors)} 筆（前 10）:')
        for f, e in errors[:10]:
            print('  ', os.path.relpath(f, SITE)[:70], e)


if __name__ == '__main__':
    main()
