#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rename_case_slugs.py — 曲目頁網址大小寫改成跟曲名（h1）一致（孝瓏 2026-12-27 12:58）

孝瓏原話：「全站的曲目頁網址也要取名的部分除了-相連，網址大小寫要跟曲目頁取名一樣」

規則：曲目頁目錄名 = 該頁 <h1> 文字，空白改 '-'，大小寫原樣保留。
  只處理「與 h1-derived 只差大小寫」的目錄（安全；不動 PML-167 那類帶作者後綴、
  日文曲名用羅馬拼音的既有命名）。

作什麼：
  1. music/library/<b>/<a>/<slug> → <h1-derived>（同專輯內無碰撞才改）
  2. 全站 html/json/js 裡舊 slug 路徑字串 → 新 slug（含 URL 編碼）
  3. 索引（tree/tree-lib/lib-index/search-index/worklinks）同步
  4. 舊→新別名寫進 bin/track_alias.json（防同步器用舊 key 復活舊頁）

用法：python3 bin/rename_case_slugs.py [--apply]
"""
import os, re, sys, html, json, urllib.parse, subprocess

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(SITE, 'music', 'library')
ALIAS = os.path.join(SITE, 'bin', 'track_alias.json')
SKIP_DIRS = {'.git', '.aside-backup', '_admin', '.editor-backups', 'node_modules'}


def h1_of(p):
    h = open(p, encoding='utf-8', errors='ignore').read()
    m = re.search(r'<h1[^>]*>([\s\S]*?)</h1>', h)
    if not m:
        return ''
    return html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()


def build_plan():
    plan = []
    alb_slugs = {}
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        rel = os.path.relpath(dp, SITE).replace(os.sep, '/')
        if rel.count('/') != 4:      # music/library/<brand>/<album>/<slug>
            continue
        h1 = h1_of(os.path.join(dp, 'index.html'))
        if not h1:
            continue
        slug = os.path.basename(dp)
        new = re.sub(r'\s+', '-', h1)
        if new == slug or new.lower() != slug.lower():
            continue
        plan.append((rel, slug, new, h1))
    # 碰撞檢查（同專輯）
    byalb = {}
    for dp, ds, fs in os.walk(LIB):
        rel = os.path.relpath(dp, SITE).replace(os.sep, '/')
        if rel.count('/') != 4:
            continue
        byalb.setdefault(os.path.dirname(rel), set()).add(os.path.basename(dp))
    ex = {r: n for r, s, n, h in plan}
    bad = []
    for alb, names in byalb.items():
        nn = {ex.get(alb + '/' + n, n) for n in names}
        if len(nn) != len(names):
            bad.append(alb)
    return [x for x in plan if os.path.dirname(x[0]) not in bad], bad


def main():
    apply_ = '--apply' in sys.argv
    plan, bad = build_plan()
    print('要改名 %d 頁；碰撞跳過專輯 %d 個' % (len(plan), len(bad)))
    for rel, s, n, h in plan[:10]:
        print('   ', rel.split('/')[-3:], '->', n)
    if not apply_:
        print('DRY-RUN（加 --apply 才寫）')
        return

    # 1. 目錄改名（git mv 保歷史）
    for rel, s, n, h in plan:
        src = os.path.join(SITE, rel)
        dst = os.path.join(SITE, os.path.dirname(rel), n)
        if os.path.exists(dst):
            print('SKIP exists', dst)
            continue
        subprocess.run(['git', 'mv', src, dst], cwd=SITE, check=False)

    # 2. 全站字串替換（長字串先換，避免前綴互吃）
    pairs = []
    for rel, s, n, h in sorted(plan, key=lambda x: -len(x[1])):
        old = '/'.join(rel.split('/')[:4]) + '/' + s
        new = '/'.join(rel.split('/')[:4]) + '/' + n
        pairs.append((old, new))
        qa, qb = urllib.parse.quote(old), urllib.parse.quote(new)
        if qa != old:
            pairs.append((qa, qb))
        pairs.append((old.lower(), new.lower()))
    pairs = list(dict.fromkeys(pairs))

    nf = 0
    for dp, ds, fs in os.walk(SITE):
        ds[:] = [d for d in ds if d not in SKIP_DIRS]
        for fn in fs:
            if not fn.endswith(('.html', '.json', '.js', '.xml', '.txt')):
                continue
            p = os.path.join(dp, fn)
            try:
                t = open(p, encoding='utf-8').read()
            except Exception:
                continue
            o = t
            for a, b in pairs:
                if a in t:
                    t = t.replace(a, b)
            if t != o:
                open(p, 'w', encoding='utf-8').write(t)
                nf += 1
    print('改到內容的檔數', nf)

    # 3. 別名
    try:
        al = json.load(open(ALIAS, encoding='utf-8'))
    except Exception:
        al = {}
    for rel, s, n, h in plan:
        al[rel] = os.path.dirname(rel) + '/' + n
    json.dump(al, open(ALIAS, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('track_alias.json', len(al), '筆')
    print('完成' if apply_ else '')


if __name__ == '__main__':
    main()
