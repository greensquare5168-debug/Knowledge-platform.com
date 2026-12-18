#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""作品頁「曲目 - 作者」列的外部網址 ↔ 該曲曲目頁視窗網址 連動
  （孝瓏 2026-12-15：「曲目頁裡的外部網址要和作品頁裡的『曲目 - 作者』連動，這樣如果 yt 上傳就可以一起換了」）

正本＝曲目頁 <div class="ytframe|srcframe" data-src="…">
  ytframe  → https://www.youtube.com/watch?v=<vid>
  srcframe → 原網址
作品頁那一列 <li>…<a href="外部" …>曲目 - 作者</a>…<a class="same" href="曲目頁">↗</a></li> 的 href 改成正本。
解析順序：先看 <a class="same" href>（同曲連結）；
        沒有 same 時用「曲目 - 作者」文字比對曲目頁 h1/albumartist（同名才換）。

用法：python3 bin/sync_work_links.py --check | --apply
"""
import os, re, sys, html, urllib.parse
from collections import Counter

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = 'library-music-lab'
LI_RE = re.compile(r'<li[^>]*>\s*<a href="([^"]+)"([^>]*)>([\s\S]*?)</a>(\s*<span class="lbl">[^<]*</span>)?(\s*<a class="same" href="([^"]+)"[^>]*>↗</a>)?')


def to_file(path):
    if not path.startswith('/'):
        return None
    fp = path.split('?')[0].split('#')[0]
    if fp.startswith('/Knowledge-platform.com/'):
        fp = fp[len('/Knowledge-platform.com/'):]
    fp = urllib.parse.unquote(fp).rstrip('/')
    return fp if fp.endswith('.html') else fp + '/index.html'


def window_of(tp):
    th = open(tp, encoding='utf-8', errors='ignore').read()
    m = re.search(r'<div class="(ytframe|srcframe)"[^>]*data-src="([^"]+)"', th)
    if not m:
        return None
    kind, url = m.group(1), html.unescape(m.group(2))
    if kind == 'ytframe':
        v = re.search(r'/embed/([A-Za-z0-9_-]+)', url)
        if v:
            return 'https://www.youtube.com/watch?v=' + v.group(1)
    return url


def build_index():
    idx = {}
    for dp, ds, fs in os.walk(os.path.join(SITE, LIB)):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if 'class="albumartist"' not in h or 'class="albumlist"' in h:
            continue
        h1 = re.search(r'<h1>([\s\S]*?)</h1>', h)
        art = re.search(r'<div class="albumartist">([\s\S]*?)</div>', h)
        if not h1:
            continue
        t = html.unescape(re.sub(r'<[^>]+>', '', h1.group(1))).strip()
        a = html.unescape(re.sub(r'<[^>]+>', '', art.group(1))).strip() if art else ''
        idx.setdefault((t, a), os.path.relpath(p, SITE))
    return idx


def main():
    apply = '--apply' in sys.argv
    idx = build_index()
    st = Counter()
    for dp, ds, fs in os.walk(os.path.join(SITE, LIB)):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if 'class="same"' not in h and '曲目' not in h:
            pass
        if '</a>' not in h:
            continue
        out = []
        for m in LI_RE.finditer(h):
            href, attrs, text, lbl, samewrap, same = m.groups()
            if not href.startswith('http'):
                continue
            tp = None
            if same:
                tp = to_file(same)
            if not tp or not os.path.isfile(os.path.join(SITE, tp)):
                t = html.unescape(re.sub(r'<[^>]+>', '', text)).strip()
                if ' - ' in t:
                    a, b = t.rsplit(' - ', 1)
                    tp = idx.get((a.strip(), b.strip()))
            if not tp:
                st['no_track'] += 1
                continue
            tp_abs = os.path.join(SITE, tp)
            if not os.path.isfile(tp_abs):
                st['track_missing'] += 1
                continue
            want = window_of(tp_abs)
            if not want:
                st['no_window'] += 1
                continue
            cur = html.unescape(href)
            if cur == want:
                st['ok'] += 1
                continue
            st['fix'] += 1
            out.append((m.start(), m.end(), m.group(0).replace('href="%s"' % href, 'href="%s"' % want, 1)))
        if out and apply:
            for s, e, rep in reversed(out):
                h = h[:s] + rep + h[e:]
            open(p, 'w', encoding='utf-8').write(h)
    print(dict(st))


if __name__ == '__main__':
    main()
