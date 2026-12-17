#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conv_role_to_unit_lm.py — 把 <span class="role">簡介/廣告</span> 列改成「小標題框」＋曲目放自己標題下方

孝瓏 2026-12-16 21:30：「簡介和廣告改成小標題，曲目移到各自標題下方」

原本（role 塞在曲目同列）:
    <li><span class="role">簡介</span><a href="...">曲名 - 作者</a><span class="lbl">（專輯）</span><a class="same" ...>↗</a></li>

改成（跟片頭曲／片尾曲同一種小標題框寫法，li class 沿用 r-intro/r-outro 的慣例）:
    <li class="r-intro"><div class="unit sm" data-label="簡介">簡介</div>
    <a href="...">曲名 - 作者</a><span class="lbl">（專輯）</span><a class="same" ...>↗</a></li>

只動 簡介 / 廣告 兩種 role；其他 role（標題／回來…）不動。
用法：python3 bin/conv_role_to_unit_lm.py [--apply] [--show 路徑字串]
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
    r'<li([^>]*)>\s*<span class="role">(簡介|廣告)</span>\s*(.*?)</li>',
    re.S,
)


def conv(html):
    n = 0

    def repl(m):
        nonlocal n
        attrs, label, inner = m.group(1), m.group(2), m.group(3).strip()
        inner = re.sub(r'\s+', ' ', inner)
        # 保留原有 class（若有），加上 r-intro（讓片頭曲的間距/框樣式套用一致）
        classes = re.findall(r'class="([^"]*)"', attrs)
        cls = classes[0].split() if classes else []
        if 'r-intro' not in cls:
            cls.append('r-intro')
        new_attrs = ' class="%s"' % ' '.join(cls)
        n += 1
        return ('<li%s><div class="unit sm" data-label="%s">%s</div> '
                '<a %s</a></li>' % (new_attrs, label, label, inner)) if inner.startswith('href') else \
               ('<li%s><div class="unit sm" data-label="%s">%s</div>%s</li>' % (new_attrs, label, label, inner))
    return PAT.sub(repl, html), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--show', default=None)
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(SITE, '**', 'index.html'), recursive=True))
    if args.show:
        files = [f for f in files if args.show in f]

    hits = pages = written = 0
    for f in files:
        s = open(f, encoding='utf-8').read()
        new, n = conv(s)
        if not n:
            continue
        pages += 1
        hits += n
        if args.apply and new != s:
            safe_write(f, new)
            written += 1
    print(f'頁面 {pages}　role 簡介/廣告 {hits} 筆' + (f'　已寫入 {written} 頁' if args.apply else '（dry-run）'))


if __name__ == '__main__':
    main()
