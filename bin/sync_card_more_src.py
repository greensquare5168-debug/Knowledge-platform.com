#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_card_more_src.py — 品牌頁專輯卡片「yt 點點點」徽章同步器（孝瓏 2026-12-22 16:15）

規則（孝瓏原話）：「專輯只要有 yt 也有摻雜其他網站的連結就要用 yt 點點點」
  → 品牌頁的專輯卡片：掃該專輯頁每一列的曲目頁來源視窗
    · 有 yt 視窗 且 有其他來源（site）→ yt 徽章 ytbadge 內加 <span class="more-src">（title="另有其他來源網站"）
    · 只有 yt → 不加 more-src（一般 yt 徽章）
    · 只有其他來源 → 不加 more-src（該卡是該站徽章，不是 yt）
    判斷沿用 sync_src_badges.src_of（yt＝曲目頁視窗，孝瓏 2026-12-22 16:12 定案）

用法：
  python3 bin/sync_card_more_src.py --check
  python3 bin/sync_card_more_src.py --apply
"""
import argparse, os, re, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from safe_html import safe_write
import sync_src_badges as SB

LIB = 'music/library'
MORE = ('<span class="more-src" title="另有其他來源網站" style="position:absolute;right:-2px;bottom:-4px;width:12px;height:12px;'
        'border-radius:50%;background:#64748b;box-shadow:0 0 0 1.5px #fff;pointer-events:none;z-index:3">'
        '<span style="position:absolute;left:50%;top:50%;width:2.5px;height:2.5px;margin:-1.25px 0 0 -1.25px;'
        'border-radius:50%;background:#fff;box-shadow:4px 0 0 #fff,-4px 0 0 #fff"></span></span>')


def album_kinds(dp):
    kinds = set()
    p = os.path.join(dp, 'index.html')
    if not os.path.isfile(p):
        return kinds
    h = open(p, encoding='utf-8', errors='ignore').read()
    for m in re.finditer(r'<li><a class="row" href="([^"]+)">(.*?)</a></li>', h, re.S):
        tp = SB.resolve(dp, m.group(1))
        if not os.path.isfile(tp):
            continue
        kinds.add(SB.src_of(tp)[0])
    return kinds


def want_more(kinds):
    return ('yt' in kinds) and bool(kinds - {'yt', 'none'})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    os.chdir(SITE)
    n = 0; files = 0
    for p in sorted(glob.glob(os.path.join(LIB, '*', 'index.html'))):
        h = open(p, encoding='utf-8').read()
        if 'codechip' not in h:
            continue
        page_dir = os.path.dirname(p)
        out = []; last = 0; hit = 0
        for m in re.finditer(r'<li>(.*?)</li>', h, re.S):
            li = m.group(1)
            mm = re.search(r'<a class="row" href="([^"]+)"', li)
            if not mm or 'class="srcb"' not in li:
                continue
            ap_ = SB.resolve(page_dir, mm.group(1))
            dp = os.path.dirname(ap_)
            w = want_more(album_kinds(dp))
            has = 'more-src' in li
            if w == has:
                continue
            if w:
                # 需 ytbadge 有 position:relative（more-src 以它為基準）
                new = li.replace('class="ytbadge ytimg" title="YouTube" style="position:static;',
                                 'class="ytbadge ytimg" title="YouTube" style="position:relative;', 1)
                # 插在該 ytbadge 內的 img 之後
                mi = re.search(r'(<span class="ytbadge[^>]*><img [^>]*>)', new)
                if not mi:
                    continue
                new = new[:mi.end()] + MORE + new[mi.end():]
            else:
                new = re.sub(r'<span class="more-src".*?</span></span>', '', li, count=1, flags=re.S)
            if new != li:
                hit += 1
                out.append(h[last:m.start(1)]); out.append(new); last = m.end(1)
                if a.check:
                    print('  ', p, mm.group(1), 'add' if w else 'del')
        if hit:
            out.append(h[last:])
            nh = ''.join(out)
            files += 1; n += hit
            if a.apply and nh != h:
                safe_write(p, nh)
    print(('check' if a.check else 'apply'), 'rows', n, 'files', files)


if __name__ == '__main__':
    main()
