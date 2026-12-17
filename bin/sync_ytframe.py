#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全站 ytframe 視窗統一（孝瓏 2026-12-15：「全站有 yt 窗口的頁面應該用同一個 yt 窗口，除了網址不同」）

規則：所有 <div class="ytframe"> 裡的 iframe 一律用同一個模板，只留 src 不同：
  <iframe src="URL" title="YouTube" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>
（修：重複的 title/loading/allow/allowfullscreen 屬性、屬性順序不一、allowfullscreen="" 寫法）

用法：
  python3 bin/sync_ytframe.py --check
  python3 bin/sync_ytframe.py --apply
"""
import argparse, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

LIB = 'library-music-lab'
TPL = ('<iframe src="{URL}" title="YouTube" loading="lazy" allow="accelerometer; autoplay; '
       'clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>')
FRAME_RE = re.compile(r'(<div class="ytframe"[^>]*>)([\s\S]*?)(</div>)')


def canon(seg):
    m = re.search(r'<iframe[^>]*src="([^"]+)"', seg)
    if not m:
        return None
    url = m.group(1)
    return TPL.format(URL=url)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--show', default='')
    a = ap.parse_args()
    os.chdir(SITE)
    st = Counter()
    files = []
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        if a.show and a.show not in dp:
            continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if 'ytframe' not in h:
            continue
        changed = [0]

        def rep(m):
            seg = m.group(2)
            new = canon(seg)
            if not new or new == seg.strip():
                st['ok'] += 1
                return m.group(0)
            st['fix'] += 1
            changed[0] += 1
            return m.group(1) + new + m.group(3)

        h2 = FRAME_RE.sub(rep, h)
        if changed[0]:
            files.append((p, changed[0]))
            if a.apply:
                if safe_write:
                    safe_write(p, h2)
                else:
                    open(p, 'w', encoding='utf-8').write(h2)
    print(dict(st), 'files', len(files))
    if a.check:
        for f, n in files[:30]:
            print('  ', f.replace(LIB + '/', ''), n)


if __name__ == '__main__':
    main()
