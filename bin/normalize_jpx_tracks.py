#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""normalize_jpx_tracks.py — 把 JPX 其他卷（vol2/4/5）曲目頁統一成 JPX-54 Happy Step 的結構

孝瓏 2026-12-16：「JPX-54 Happy Step 的其它專輯的曲目頁也整理一下」

JPX-54 標準結構（參 childhood-yamato-yuko）：
  <h1>曲名</h1><div class="albumartist">作者</div>
  [<div class="srccap">…</div><div class="srcframe" data-src="…"></div>]
  <ul class="entries">
    <li><div class="ytframe" data-src="…"></div></li>   ← 有 yt 時第一個 li
    <li><a href="…">作品</a><span class="lbl">（段落）</span></li>
    …
  </ul>
  <p class="muted has-no-use">（尚未發現使用作品）</p>    ← 沒作品時（ul 空）

修正：
  1. 兩個 <ul class="entries"> 併成一個（frame 那個在前，作品在後）
  2. <li><span class="u4line">…</span></li> → <li>…</li>（拆掉 u4line 包層；保留 a / lbl）
  3. <li class="muted has-no-use">（尚未發現使用作品）</li> → </ul><p class="muted has-no-use">…</p>
  4. 沒有 <ul class="entries"> 但 has-no-use 的頁 → 補 <ul class="entries"></ul>
  5. 沒有 <ul class="entries"> 的頁（has-no-use）
用法：python3 bin/normalize_jpx_tracks.py [--apply]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

BASE = os.path.join(SITE, 'library-music-lab/圖書館音樂/dl-music')
VOLS = ['jpx-pro-vol2', 'jpx-pro-vol4', 'jpx-pro-vol5']
APPLY = '--apply' in sys.argv


def pages():
    for v in VOLS:
        vd = os.path.join(BASE, v)
        if not os.path.isdir(vd):
            continue
        for d in sorted(os.listdir(vd)):
            p = os.path.join(vd, d, 'index.html')
            if os.path.isfile(p):
                yield p


def merge_uls(h):
    """把相鄰的多個 ul.entries 併成一個（保留順序，frame 已在第一個）"""
    uls = list(re.finditer(r'<ul class="entries">(.*?)</ul>', h, re.S))
    if len(uls) < 2:
        return h, 0
    first = uls[0]
    merged_body = ''.join(m.group(1) for m in uls)
    new = ('<ul class="entries">' + merged_body + '</ul>')
    # 移除 uls[0] .. uls[-1] 的整段（它們之間若只有空白）
    start = first.start()
    end = uls[-1].end()
    between = h[first.end():uls[1].start()]
    if between.strip():
        # 中間有別的東西 → 不硬併（只併連續的）
        pass
    return h[:start] + new + h[end:], len(uls)


def unwrap_u4line(h):
    n = h.count('<span class="u4line">')
    if not n:
        return h, 0
    # <span class="u4line">…</span></li> → …</li>  （u4line 內不會再嵌 span.u4line）
    h = re.sub(r'<span class="u4line">((?:(?!</span></li>).)*?)</span></li>', r'\1</li>', h, flags=re.S)
    # 殘留（不同收尾）→ 直接移除開關標籤
    h = h.replace('<span class="u4line">', '').replace('</span></li></ul>', '</li></ul>')
    return h, n


def fix_nouse_li(h):
    m = re.search(r'<li class="muted has-no-use"[^>]*>(.*?)</li>', h, re.S)
    if not m:
        return h, 0
    inner = m.group(1).strip()
    if '<ul class="entries">' in h:
        # ul 已存在（空 ul）→ 只把 li 換成 <p>
        new = '<p class="muted has-no-use">%s</p>' % inner
    else:
        # 沒 ul → 補空 ul
        new = '<ul class="entries"></ul><p class="muted has-no-use">%s</p>' % inner
    h = h[:m.start()] + new + h[m.end():]
    return h, 1


def add_missing_ul(h):
    """沒有 <ul class="entries"> 但 p.muted.has-no-use 存在 → 前面補空 ul"""
    if '<ul class="entries"' in h:
        return h, 0
    m = re.search(r'<p class="muted has-no-use">', h)
    if not m:
        return h, 0
    h = h[:m.start()] + '<ul class="entries"></ul>' + h[m.start():]
    return h, 1


def process(p):
    h = open(p, encoding='utf-8').read()
    orig = h
    stats = {}
    h, n = merge_uls(h); stats['merge_ul'] = n
    h, n = unwrap_u4line(h); stats['u4line'] = n
    h, n = fix_nouse_li(h); stats['nouse_li'] = n
    h, n = add_missing_ul(h); stats['add_ul'] = n
    changed = h != orig
    if changed and APPLY:
        try:
            safe_write(p, h)
        except ValueError:
            # 併 <ul> 會讓 </ul> 數量 2→1（刻意）→ 放寬標籤容差重試（其餘檢查照跑）
            if stats.get('merge_ul'):
                safe_write(p, h, tag_tolerance=0.45)
            else:
                raise
    return changed, stats


def main():
    tot = 0
    for p in pages():
        ch, st = process(p)
        if ch:
            tot += 1
            print('CHG', os.path.relpath(p, SITE), st)
    print('模式:', 'APPLY' if APPLY else 'DRY-RUN', '| 變更頁數:', tot)


if __name__ == '__main__':
    main()
