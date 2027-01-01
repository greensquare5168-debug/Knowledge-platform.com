#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_crumb_track_name.py — 曲目頁「麵包屑末段曲名」對齊頁面 <h1>（孝瓏 2027-01-01）

背景：孝瓏發現 BR/451/Nightime-Magic 的麵包屑末段寫「Turn On To」，但頁面標頭（<h1>）
      是「Nightime Magic」→ 要求「麵包屑中的曲名要跟標頭的曲名一樣」，並做成同步器。

規則：
  - 只處理「曲目頁」（含 <div class="albumartist"> 的 music/library/**/index.html）
  - 取 <div class="crumb">…</div>，以 ' / ' 切段，末段文字改成 <h1> 的原始內容（保留原標籤/連結結構）
  - 末段若是 <a …>…</a> 只改 inner text，href 不動
  - 不改麵包屑前段（品牌、專輯名）與其他 HTML

用法：
  python3 bin/sync_crumb_track_name.py --check   # 列出不一致（預設）
  python3 bin/sync_crumb_track_name.py --apply   # 寫入
"""
import argparse
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safe_html import safe_write

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'music', 'library')
CRUMB_RE = re.compile(r'(<div class="crumb">)(.*?)(</div>)', re.S)
H1_RE = re.compile(r'<h1>(.*?)</h1>', re.S)
SEP_RE = re.compile(r'(\s+/\s+)(?!.*\s+/\s+)', re.S)  # 最後一個 ' / ' 分隔
AFTER_A_RE = re.compile(r'(</a>\s*/\s*)(?!.*</a>)', re.S)  # 最後一個 </a> / 之後都是末段


def plain(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def split_point(crumb_inner):
    """回傳末段起點；優先用「最後一個 </a> / 」，沒有才用最後一個 ' / '。"""
    m = list(AFTER_A_RE.finditer(crumb_inner))
    if m:
        return m[-1].end()
    m = list(SEP_RE.finditer(crumb_inner))
    if m:
        return m[-1].end()
    return None


def fix_crumb(crumb_inner, h1_raw):
    cut = split_point(crumb_inner)
    if cut is None:
        return None
    head, tail = crumb_inner[:cut], crumb_inner[cut:]
    # 末段若包在 <a ...>…</a>
    ma = re.match(r'^(\s*<a[^>]*>)(.*?)(</a>\s*)$', tail, re.S)
    if ma:
        new_tail = ma.group(1) + h1_raw + ma.group(3)
    else:
        new_tail = h1_raw
    return head + new_tail


def iter_track_pages():
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        s = open(p, encoding='utf-8').read()
        if '<div class="albumartist">' not in s:
            continue
        yield p, s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--limit', type=int, default=20)
    a = ap.parse_args()

    bad = []
    total = 0
    for p, s in iter_track_pages():
        mc = CRUMB_RE.search(s)
        mh = H1_RE.search(s)
        if not mc or not mh:
            continue
        total += 1
        crumb_inner = mc.group(2)
        h1_raw = mh.group(1).strip()
        cut = split_point(crumb_inner)
        if cut is None:
            continue
        tail = crumb_inner[cut:]
        if plain(tail) == plain(h1_raw):
            continue
        new_inner = fix_crumb(crumb_inner, h1_raw)
        if not new_inner:
            continue
        bad.append((p, plain(tail), plain(h1_raw)))
        if a.apply:
            new_s = s[:mc.start(2)] + new_inner + s[mc.end(2):]
            safe_write(p, new_s)

    print('曲目頁 %d｜麵包屑曲名不一致 %d 頁' % (total, len(bad)))
    for p, old, new in bad[:a.limit]:
        print('  ✎ %s  %r → %r' % (p, old, new))
    if not a.apply and len(bad) > a.limit:
        print('  … 還有 %d 頁' % (len(bad) - a.limit))
    if a.apply:
        print('已套用 %d 頁' % len(bad))
    return 0 if not bad or a.apply else 1


if __name__ == '__main__':
    sys.exit(main())
