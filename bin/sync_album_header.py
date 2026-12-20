#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_album_header.py — 專輯頁頁眉同步器（孝瓏 2026-12-20 14:59）

需求原話：「另外專輯名下面不需要寫風格，加入同步器，頂端都是圖片、專輯名和編號，
          除了圖片文字不同，位置要固定」

專輯頁（＝有 <div class="albumhero"> 的頁面）頁眉固定結構：
    <div class="albumhero">
      <div class="herocover" style="background-image:url('…')"></div>
      <div class="heroinfo">
        <h1>專輯名</h1>
        <div class="albumcode">編號</div>      ← 只留這兩行
      </div>
    </div>
規則：
  1. heroinfo 內的 <div class="albumartist">「風格」</div> → 刪掉（專輯名下面不要寫風格）
  2. 沒有 albumcode 的（但 crumb 尾段有「PCPM-003 專輯名」編號）→ 補上
  3. 沒有 herocover 的 → 不動（只回報），因為沒有封面來源
另外 albumhero 內的順序固定：herocover → heroinfo(h1 → albumcode)

用法：
    python3 bin/sync_album_header.py            # 預覽
    python3 bin/sync_album_header.py --apply    # 寫入
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:  # pragma: no cover
    safe_write = None

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(BASE, 'music', 'library')

HERO = re.compile(r'(<div class="albumhero">)(.*?)(<ul class="albumlist")', re.S)
ARTIST = re.compile(r'\s*<div class="albumartist">.*?</div>', re.S)
CODE = re.compile(r'<div class="albumcode">(.*?)</div>', re.S)
CODE_TAG = re.compile(r'<div class="albumcode">.*?</div>', re.S)
CRUMB_CODE = re.compile(r'>([A-Z]{2,}[A-Z0-9]*-\d+[A-Z0-9]*)\s')


def crumb_code(h):
    m = re.search(r'<div class="crumb">(.*?)</div>', h, re.S)
    if not m:
        return ''
    m2 = CRUMB_CODE.search(m.group(1))
    return m2.group(1) if m2 else ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--show', default='')
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(LIB, '*', '*', 'index.html')))
    n_album = n_del = n_add = 0
    miss_cover = []
    for p in files:
        if a.show and a.show not in p:
            continue
        try:
            h = open(p, encoding='utf-8').read()
        except Exception:
            continue
        if 'class="albumhero"' not in h:
            continue
        n_album += 1
        m = HERO.search(h)
        if not m:
            continue
        seg = m.group(2)
        new = seg
        if 'herocover' not in seg:
            miss_cover.append(p)
        if 'class="albumartist"' in seg:
            new = ARTIST.sub('', new)
            n_del += 1
        if 'albumcode' not in new:
            c = crumb_code(h)
            if c:
                new = re.sub(r'(<h1>.*?</h1>)', r'\1<div class="albumcode">%s</div>' % c,
                             new, count=1, flags=re.S)
                n_add += 1
        # 順序：albumcode 一定在 h1 之後
        if new != seg:
            h2 = h[:m.start(2)] + new + h[m.end(2):]
            if a.apply:
                if safe_write:
                    safe_write(p, h2, tag_tolerance=0.0)
                else:
                    open(p, 'w', encoding='utf-8').write(h2)
    print(f'專輯頁 {n_album}｜刪風格列 {n_del}｜補編號 {n_add}｜無封面 {len(miss_cover)}')
    for p in miss_cover[:5]:
        print('   ', p.replace(BASE + os.sep, ''))


if __name__ == '__main__':
    main()
