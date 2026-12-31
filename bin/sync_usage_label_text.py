#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_usage_label_text.py — 曲目頁「使用作品」標記文字 ← 作品頁段落顯示文字（孝瓏 2027-01-01）

背景：作品頁段落 <div class="unit" data-label="A">B</div> 的 A（data-label）與 B（畫面上顯示的
段落文字）偶爾不同（例如 黑蕉FUN輕鬆 EP01：data-label="黑蕉偵探社 Hello Kitty夢幻餐廳"、
顯示文字="黑蕉偵探社 尋找夢幻餐廳"）。各同步器（sync_usage_from_works 等）讀 data-label，
所以曲目頁的使用作品標記會停在舊字樣，跟使用者在作品頁看到的段落文字不一致。

本同步器：把作品頁每個 .unit 的「data-label → 顯示文字」整理成對照表，再把曲目頁使用列
<span class="lbl">（…）</span> 裡的字樣換成顯示文字（支援「A、B」多段合併字樣，逐段比對）。
沒對應到的一律不動（安全）。

用法：
  python3 bin/sync_usage_label_text.py            # 檢查
  python3 bin/sync_usage_label_text.py --apply    # 寫入
"""
import argparse
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safe_html import safe_write

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'music')

UNIT = re.compile(r'<div class="unit[^>]*data-label="([^"]*)"[^>]*>(.*?)</div>', re.S)
LI = re.compile(r'(<li[^>]*>\s*<a href="([^"]+)"[^>]*>.*?</a>\s*<span class="lbl">（)([^<]*)(）</span>)', re.S)


def build_maps():
    """{work_page_rel_path: {data_label: displayed_text}}（只收兩者不同的）"""
    maps = {}
    base = os.path.join(LIB, 'company')
    for dp, ds, fs in os.walk(base):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        t = open(p, encoding='utf-8', errors='ignore').read()
        mp = {}
        for m in UNIT.finditer(t):
            lab = html.unescape(m.group(1)).strip()
            txt = html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
            if lab and txt and lab != txt:
                mp[lab] = txt
        if mp:
            rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
            maps[rel] = mp
    return maps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    maps = build_maps()
    changed = 0
    samples = []
    used = {}  # work_rel -> set((old_label, new_text))
    lib = os.path.join(LIB, 'library')
    for dp, ds, fs in os.walk(lib):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        t = open(p, encoding='utf-8', errors='ignore').read()
        if '<span class="lbl">' not in t:
            continue

        def rep(m):
            nonlocal changed
            href = m.group(2)
            href = href.replace('/Knowledge-platform.com/', '').lstrip('./')
            fp = href.rstrip('/') + '/index.html'
            mp = maps.get(fp)
            if not mp:
                return m.group(0)
            lbl = html.unescape(m.group(3))
            parts = lbl.split('、')
            out, ch = [], False
            for pt in parts:
                if pt in mp and mp[pt] != pt:
                    out.append(mp[pt])
                    ch = True
                    used.setdefault(fp, set()).add((pt, mp[pt]))
                else:
                    out.append(pt)
            if not ch:
                return m.group(0)
            new = '、'.join(out)
            changed += 1
            if len(samples) < 15:
                samples.append((os.path.relpath(p, ROOT), lbl, new))
            return m.group(1) + html.escape(new, quote=False) + m.group(4)

        nt = LI.sub(rep, t)
        if nt != t and args.apply:
            safe_write(p, nt)

    # 同步把作品頁 data-label 改成顯示文字（否則 sync_usage_from_works 會用 data-label 蓋回去）
    wlab_fixed = 0
    if args.apply and used:
        for rel, pairs in used.items():
            wp = os.path.join(ROOT, rel)
            wt = open(wp, encoding='utf-8', errors='ignore').read()
            nt = wt
            for old_l, new_t in pairs:
                a = 'data-label="%s"' % html.escape(old_l, quote=True)
                b = 'data-label="%s"' % html.escape(new_t, quote=True)
                if a in nt:
                    nt = nt.replace(a, b, 1)
                    wlab_fixed += 1
            if nt != wt:
                safe_write(wp, nt)
    print('作品頁 data-label 對齊顯示文字：%d 筆' % wlab_fixed)
    print('曲目頁標記文字需對齊作品頁顯示文字：%d 筆' % changed)
    for r, a, b in samples:
        print('  -', r, ':', a, '→', b)
    if not args.apply:
        print('(dry run — 加 --apply 才寫)')


if __name__ == '__main__':
    main()
