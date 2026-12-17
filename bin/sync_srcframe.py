#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""非 YT 來源視窗統一（孝瓏 2026-12-15：「另外 yt 連結以外的窗口要跟 yt 窗口一樣大，而且共用窗口，除連結不同」）

規則：
  1. <div class="srcframe" …> 內 iframe 一律用同一個模板（同 ytframe 的 iframe 屬性，只有 src/title 不同）
  2. 視窗框大小與 .ytframe 一致 → 移除行內 style="height:…" 與 data-nofit/data-h 等舊調整
     （框高由 style.css 的 v382 規則統一改成與 ytframe 相同：width:100%; aspect-ratio:16/9 疊在 695px 之上？→
       實作：CSS 直接讓 .srcframe 跟 .ytframe 一樣高，JS fitSrc 的舊縮放也要停用）
  3. 保留 div 上的 data-* 不動，只拔掉會影響高度的 style
用法：
  python3 bin/sync_srcframe.py --check | --apply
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
TPL = ('<iframe src="{URL}" title="{TITLE}" loading="lazy" referrerpolicy="no-referrer" '
       'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
       'allowfullscreen></iframe>')
FRAME_RE = re.compile(r'(<div class="srcframe[^"]*")([^>]*?)>(\s*)([\s\S]*?)(\s*</div>)')
IFR_RE = re.compile(r'<iframe[^>]*>')


def canon_frame(rest, inner):
    """回傳 (new_div_attrs, new_inner)"""
    ifr = IFR_RE.search(inner)
    if not ifr:
        return None
    m = re.search(r'src="([^"]+)"', ifr.group(0))
    if not m:
        return None
    url = m.group(1)
    tm = re.search(r'title="([^"]*)"', ifr.group(0))
    title = tm.group(1) if tm else '來源網站'
    if not title.strip():
        title = '來源網站'
    new_ifr = TPL.format(URL=url, TITLE=title)
    # div 去掉 style="…"（高度會被 CSS 統一），其他資料屬性保留
    r = rest
    r = re.sub(r'\s*style="[^"]*"', '', r)
    r = re.sub(r'\s*data-h="\d+"', '', r)
    new_inner = IFR_RE.sub(new_ifr, inner)
    # 只留一個 iframe（舊頁可能殘留 </iframe> 或第二個）
    first = IFR_RE.search(new_inner)
    if first:
        new_inner = new_inner[first.start():first.start() + len(new_ifr)]
    return r, new_inner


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
        if 'srcframe' not in h:
            continue
        n = [0]

        def rep(m):
            got = canon_frame(m.group(2), m.group(4))
            if not got:
                st['noiframe'] += 1
                return m.group(0)
            new_rest, new_inner = got
            want = m.group(1) + new_rest + '>' + m.group(3) + new_inner + m.group(5)
            if want == m.group(0):
                st['ok'] += 1
                return m.group(0)
            st['fix'] += 1
            n[0] += 1
            return want

        h2 = FRAME_RE.sub(rep, h)
        if n[0]:
            files.append((p, n[0]))
            if a.apply:
                if safe_write:
                    safe_write(p, h2)
                else:
                    open(p, 'w', encoding='utf-8').write(h2)
    print(dict(st), 'files', len(files))
    for f, n in files[:20]:
        print('  ', f.replace(LIB + '/', ''), n)


if __name__ == '__main__':
    main()
