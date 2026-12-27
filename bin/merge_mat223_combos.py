#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""merge_mat223_combos.py — 孝瓏 2026-12-27 14:26：
MAT-223 Comedy Combos 各組曲目合併，只留「<前綴> Combo」

孝瓏原話：「Comedy Combos MAT-223每個曲目合併取Combo，像Heavens Above、Heavens Hallelujah、
Heavens Combo合併取Heavens Combo，有Heavens Above的作品頁的Heavens Above也要改成Heavens Combo」

做四件事：
  1. 每個「<X> Combo」頁收進同前綴其他曲目頁的使用作品（去重、照網站排法）
  2. 作品頁 data-wl／顯示名 指向同組其他曲目的 → 改指「<X> Combo」，顯示名改「<X> Combo - 作者」
  3. 專輯頁 MAT/223 與索引 JSON 只留「<X> Combo」那列
  4. 舊曲目頁資料夾下架
用法：python3 bin/merge_mat223_combos.py [--apply]
"""
import json, os, re, sys, shutil, html

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SITE, 'bin'))
from safe_html import safe_write

ALB_DIR = 'music/library/MAT/223'
apply_ = '--apply' in sys.argv
changed_files = []


def rd(p):
    return open(p, encoding='utf-8').read()


def wr(p, s, tag_tolerance=None, min_ratio=None):
    if apply_:
        safe_write(p, s, tag_tolerance=tag_tolerance, min_ratio=min_ratio)
    changed_files.append(p)


# ── 找出各組 ────────────────────────────────────────────────
adir = os.path.join(SITE, ALB_DIR)
slugs = sorted(d for d in os.listdir(adir) if os.path.isfile(os.path.join(adir, d, 'index.html')))
groups = {}   # prefix(lower) → (combo_slug, [other slugs])
for s in slugs:
    if s.endswith('-Combo'):
        groups[s[:-len('-Combo')].lower()] = s
merges = {}   # old_slug → combo_slug
for s in slugs:
    if s.endswith('-Combo'):
        continue
    for pre_l, comboS in groups.items():
        # prefix 邊界比對：'Heavens-Above' 的 'heavens' 為前綴且下一個字是 '-'
        low = s.lower()
        if low == pre_l or low.startswith(pre_l + '-'):
            merges[s] = comboS
            break
print('併入組數 %d：' % len(merges))
for k, v in merges.items():
    print('   %-24s → %s' % (k, v))

# ── 1. 合併使用作品列 ─────────────────────────────────────────
def entries_of(slug):
    p = os.path.join(adir, slug, 'index.html')
    h = rd(p)
    m = re.search(r'<ul class="entries">(.*?)</ul>', h, re.S)
    return re.findall(r'<li[^>]*>.*?</li>', m.group(1), re.S) if m else []

by_combo = {}
for old, combo in merges.items():
    by_combo.setdefault(combo, []).append(old)

for combo, olds in by_combo.items():
    rows, seen = [], set()
    for slug in [combo] + olds:
        for li in entries_of(slug):
            a = re.search(r'<a href="([^"]+)"', li)
            if not a:
                continue
            if a.group(1) in seen:
                continue
            seen.add(a.group(1))
            rows.append(li)
    p = os.path.join(adir, combo, 'index.html')
    h = rd(p)
    h2 = re.sub(r'<ul class="entries">.*?</ul>',
                '<ul class="entries">' + ''.join(x if x.endswith('\n') else x + '\n' for x in rows) + '</ul>',
                h, count=1, flags=re.S)
    if rows:
        h2 = h2.replace('<p class="muted has-no-use">（尚未發現使用作品）</p>', '')
    if h2 != h:
        wr(p, h2)
    print('%-16s 使用作品 %d 筆' % (combo, len(rows)))

# ── 2. 作品頁 data-wl / wlname（全站，含 library 以外的公司頁）──────
nw = 0
for dp, ds, fs in os.walk(os.path.join(SITE, 'music')):
    ds[:] = [d for d in ds if d not in ('.git', '.aside-backup', '_admin', '.editor-backups')]
    if 'index.html' not in fs:
        continue
    p = os.path.join(dp, 'index.html')
    if os.path.dirname(p) == os.path.join(SITE, ALB_DIR):
        continue          # 專輯頁由第 3 步處理
    h = rd(p)
    if '/MAT/223/' not in h:
        continue
    h2 = h
    for old, combo in merges.items():
        oldp = ALB_DIR + '/' + old
        newp = ALB_DIR + '/' + combo
        title_old = old.replace('-', ' ')
        title_new = combo.replace('-', ' ')
        # data-wl 改指向 Combo
        h2 = h2.replace('data-wl="%s"' % oldp, 'data-wl="%s"' % newp)
        h2 = h2.replace('/Knowledge-platform.com/%s"' % oldp, '/Knowledge-platform.com/%s"' % newp)
        # 顯示名：Only inside this li
        h2 = re.sub(r'(data-wl="%s"[^>]*class="wlname">)%s( - )' % (re.escape(newp), re.escape(title_old)),
                    lambda _m, _t=title_new: _m.group(1) + _t + _m.group(2), h2)
    if h2 != h:
        wr(p, h2)
        nw += 1
        print('作品頁改', p.replace(SITE + '/', ''))
print('作品頁改 %d 頁' % nw)

# ── 3. 專輯頁 MAT/223：移除舊列 ───────────────────────────────
al = os.path.join(adir, 'index.html')
h = rd(al)
gone = 0
for old in merges:
    link = '/Knowledge-platform.com/%s/%s"' % (ALB_DIR, old)
    while link in h:
        i = h.find(link)
        s = h.rfind('<li>', 0, i)
        e = h.find('</li>', i)
        if s < 0 or e < 0:
            break
        h = h[:s] + h[e + 5:]
        gone += 1
if gone:
    # 刻意移除同組非 Combo 列（44 列 → 17 列）
    wr(al, h, tag_tolerance=0.3, min_ratio=0.3)
print('專輯頁移除 %d 列' % gone)

# ── 4. 索引 JSON ────────────────────────────────────────────
olds = set(merges)
for fn in ('lib-index.json', 'tree-lib.json', 'tree.json', 'search-index.json'):
    p = os.path.join(SITE, fn)
    d = json.load(open(p, encoding='utf-8'))

    if fn == 'search-index.json':
        keep = [e for e in d if not any((e.get('p') or '').rstrip('/').endswith('/' + o)
                                        for o in olds)]
        c = len(d) - len(keep)
        if c:
            if apply_:
                json.dump(keep, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            changed_files.append(p)
            print('%s 移除 %d 節點' % (fn, c))
        continue

    hit = [0]

    def prune(o):
        if isinstance(o, list):
            keep = []
            for x in o:
                hv = ''
                if isinstance(x, dict):
                    hv = (x.get('h') or '').rstrip('/')
                if hv and any(hv.endswith(o2) for o2 in olds):
                    hit[0] += 1
                    continue
                keep.append(x)
            o[:] = keep
            for x in o:
                prune(x)
        elif isinstance(o, dict):
            for v in o.values():
                prune(v)
    prune(d)
    if hit[0]:
        if apply_:
            json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        changed_files.append(p)
        print('%s 移除 %d 節點' % (fn, hit[0]))

# ── 5. 舊曲目頁下架 ───────────────────────────────────────────
for old in merges:
    d = os.path.join(adir, old)
    if os.path.isdir(d):
        if apply_:
            shutil.rmtree(d)
        print('下架曲目頁', old)

print('---', '已寫入' if apply_ else '預覽（加 --apply 才寫）', len(changed_files), '檔')
