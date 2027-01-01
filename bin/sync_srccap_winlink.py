#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_srccap_winlink.py — 非 YouTube 視窗一律要有「前往網站」按鈕（孝瓏 2027-01-01）

孝瓏原話：「少了前往網站按鈕，加入同步器，除了YT窗口外，非YT的窗口都要有「前往網站」按鈕」

背景：ATMOS/175 Egyptian Village 等頁把 UPM 網址放進 <div class="ytframe">（誤標成 YT 視窗）
      → 沒有 <div class="srccap">來源網站：… 前往網站 ↗</div>，畫面只剩破圖。

規則（只動曲目頁＝music/library/**/index.html 且含 <div class="albumartist">）：
  A. <div class="ytframe" data-src="URL">，URL 不是 youtube → 換成
     <div class="srccap">來源網站：<label> <a class="winlink" href="URL" rel="noopener" target="_blank">前往網站 ↗</a></div>
     <div class="srcframe" data-src="URL"></div>
  B. 有 srcframe 但沒有 srccap → 在 srcframe 正上方插入 srccap（網址取 data-src 或裡面 iframe src）
  C. 有 srccap 但沒有 winlink → 補上 winlink（網址同上）
  D. YouTube 的 ytframe → 不動；沒有任何視窗的頁 → 不動

用法：
  python3 bin/sync_srccap_winlink.py --check
  python3 bin/sync_srccap_winlink.py --apply
"""
import argparse
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from safe_html import safe_write

LIB = os.path.join(SITE, 'music', 'library')

YTFRAME_RE = re.compile(r'<div class="ytframe" data-src="([^"]+)"></div>')
SRCFRAME_RE = re.compile(r'<div class="srcframe"[^>]*>')
SRCFRAME_DATA_RE = re.compile(r'<div class="srcframe"[^>]*data-src="([^"]+)"')
IFRAME_SRC_RE = re.compile(r'<iframe[^>]*\bsrc="([^"]+)"')
SRCCAP_RE = re.compile(r'<div class="srccap">.*?</div>', re.S)


def label_of(url, labels):
    host = urlparse(url).netloc
    bare = host.lower().removeprefix('www.')
    return labels.get(bare, host or url)


def load_labels():
    """既有 srccap 的「來源網站：label」→ 用主機名對照（去 www.）挑最常用寫法。"""
    labels = {}
    import collections
    c = collections.Counter()
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        s = open(os.path.join(dp, 'index.html'), encoding='utf-8').read()
        for m in re.finditer(r'<div class="srccap">來源網站：([^<]*)<a class="winlink" href="([^"]*)"', s):
            h = urlparse(m.group(2)).netloc.lower().removeprefix('www.')
            c[(h, m.group(1).strip())] += 1
    for (h, lbl), _n in c.most_common():
        labels.setdefault(h, lbl)
    return labels


def cap_html(url, labels):
    return ('<div class="srccap">來源網站：%s <a class="winlink" href="%s" rel="noopener" target="_blank">前往網站 ↗</a></div>'
            % (label_of(url, labels), url))


def fix_page(s, labels):
    """回傳 (new_s, notes, changed)"""
    notes = []
    new = s

    # A. 非 YT 的 ytframe → srccap + srcframe
    m = YTFRAME_RE.search(new)
    if m and 'youtube' not in m.group(1):
        url = m.group(1)
        rep = cap_html(url, labels) + '<div class="srcframe" data-src="%s"></div>' % url
        new = new[:m.start()] + rep + new[m.end():]
        notes.append('ytframe->srcframe')

    # B/C. 剩下的 srcframe（data-src 或 inline iframe）
    if not re.search(r'<div class="srcframe"', new):
        return new, notes, new != s

    url = None
    md = SRCFRAME_DATA_RE.search(new)
    if md:
        url = md.group(1)
    else:
        mi = IFRAME_SRC_RE.search(new)
        if mi:
            url = mi.group(1)

    mc = SRCCAP_RE.search(new)
    if not mc:
        mf = SRCFRAME_RE.search(new)
        if url and mf:
            new = new[:mf.start()] + cap_html(url, labels) + '\n' + new[mf.start():]
            notes.append('add srccap')
    elif 'class="winlink"' not in mc.group(0):
        if url:
            cap = mc.group(0)
            # 補在 </div> 前（保留既有文字）
            inner = cap[len('<div class="srccap">'):-len('</div>')].rstrip()
            new_cap = ('<div class="srccap">' + inner +
                       ' <a class="winlink" href="%s" rel="noopener" target="_blank">前往網站 ↗</a></div>'
                       % url)
            new = new[:mc.start()] + new_cap + new[mc.end():]
            notes.append('add winlink')
    return new, notes, new != s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--limit', type=int, default=20)
    args = ap.parse_args()

    labels = load_labels()
    todo = []
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        s = open(p, encoding='utf-8').read()
        if '<div class="albumartist">' not in s:
            continue
        new, notes, changed = fix_page(s, labels)
        if changed:
            todo.append((p, notes))
            if args.apply:
                safe_write(p, new)

    print('要補「前往網站」的曲目頁 %d 頁' % len(todo))
    for p, n in todo[:args.limit]:
        print('  -', os.path.relpath(p, os.path.dirname(SITE)), '+'.join(n))
    if len(todo) > args.limit:
        print('  … 另有 %d 頁' % (len(todo) - args.limit))
    if args.apply and todo:
        print('✅ 已寫入 %d 頁' % len(todo))
    if args.check and todo:
        sys.exit(1)


if __name__ == '__main__':
    main()
