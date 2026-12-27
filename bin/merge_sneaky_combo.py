#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""merge_sneaky_combo.py — 孝瓏 2026-12-27 12:01 交辦：MAT-223 Sneaky Suburbia／Sneaky Mambo 併入 Sneaky Combo

做四件事（一次性，跑完由同步器接手）：
  1. 三個曲目頁的使用作品合併到 Sneaky-Combo（Sneaky-Suburbia 的 2 筆＋Sneaky-Mambo 空 → 併入 6 筆）
  2. 作品頁 data-wl／wlname 指向舊頁的 → 改指 Sneaky-Combo，顯示名改 Sneaky Combo
  3. 專輯頁 MAT/223 的兩列（Sneaky Suburbia／Sneaky Mambo）移除，只留 Sneaky Combo
  4. 四個索引 JSON 移除舊曲目節點
用法：python3 bin/merge_sneaky_combo.py [--apply]
"""
import json, os, re, sys, glob, html, shutil

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SITE, 'bin'))
from safe_html import safe_write

OLD = ['music/library/MAT/223/Sneaky-Suburbia', 'music/library/MAT/223/Sneaky-Mambo']
NEW = 'music/library/MAT/223/Sneaky-Combo'
TITLE = 'Sneaky Combo'
ALBUM = 'MAT-223 Comedy Combos'
ARTIST = 'Henrik Lars Wikstrom &amp; Stephen Paul Martin'

apply_ = '--apply' in sys.argv
log = []


def rd(p):
    return open(p, encoding='utf-8').read()


def wr(p, s, tag_tolerance=None):
    if apply_:
        safe_write(p, s, tag_tolerance=tag_tolerance)
    log.append(p)


# ── 1. 曲目頁：合併使用作品列 ────────────────────────────────
TRACKS = {k: os.path.join(SITE, k, 'index.html') for k in OLD + [NEW]}
entries = {}   # key → list of (href, label)
for k, p in TRACKS.items():
    h = rd(p)
    m = re.search(r'<ul class="entries">(.*?)</ul>', h, re.S)
    rows = []
    if m:
        for li in re.findall(r'<li[^>]*>.*?</li>', m.group(1), re.S):
            a = re.search(r'<a href="([^"]+)"', li).group(1)
            lm = re.search(r'<span class="lbl">([^<]*)</span>', li)
            rows.append((a, lm.group(1) if lm else ''))
    entries[k] = rows

merged, seen = [], set()
for k in OLD + [NEW]:
    for r in entries[k]:
        if r[0] in seen:
            continue
        seen.add(r[0])
        merged.append(r)
print('合併後使用作品 %d 筆' % len(merged))
for a, l in merged:
    print('   ', a.replace('/Knowledge-platform.com/', ''), l)

h = rd(TRACKS[NEW])
lis = ''.join('<li><a href="%s">%s</a>%s</li>\n' % (a, html.unescape(re.sub(r'.*/music/company/', '', a)).strip('/'),
                                                   ('<span class="lbl">%s</span>' % l if l else ''))
              for a, l in merged)
# 用頁面實際的連結文字（從舊頁複製整列比較安全）
def li_of(key, href):
    p = TRACKS[key]
    hh = rd(p)
    for m in re.finditer(r'<li[^>]*>.*?</li>', hh, re.S):
        if 'href="%s"' % href in m.group(0):
            return m.group(0)
    return None

out_lis = []
for a, l in merged:
    li = None
    for k in OLD + [NEW]:
        li = li_of(k, a)
        if li:
            break
    out_lis.append(li)
body = ''.join(x + ('\n' if not x.endswith('\n') else '') for x in out_lis)
h2 = re.sub(r'<ul class="entries">.*?</ul>', '<ul class="entries">' + body + '</ul>', h, count=1, flags=re.S)
h2 = h2.replace('<p class="muted has-no-use">（尚未發現使用作品）</p>', '')
if h2 != h:
    wr(TRACKS[NEW], h2)
    print('Sneaky-Combo 曲目頁使用作品 → %d 筆' % len(out_lis))

# 舊曲目頁下架
for k in OLD:
    d = os.path.join(SITE, k)
    if os.path.isdir(d):
        if apply_:
            shutil.rmtree(d)
        print('下架曲目頁', k)

# ── 2. 作品頁 data-wl / wlname ────────────────────────────────
nw = 0
for dp, ds, fs in os.walk(os.path.join(SITE, 'music')):
    ds[:] = [d for d in ds if d not in ('.git', '.aside-backup', '_admin', '.editor-backups')]
    if 'index.html' not in fs:
        continue
    p = os.path.join(dp, 'index.html')
    if '/music/library/' in p.replace(SITE, ''):
        continue
    h = rd(p)
    if 'Sneaky-Suburbia' not in h and 'Sneaky-Mambo' not in h:
        continue
    h2 = h
    for old in OLD:
        slug = old.split('/')[-1]
        h2 = h2.replace('data-wl="%s"' % old, 'data-wl="%s"' % NEW)
        h2 = h2.replace('/Knowledge-platform.com/%s"' % old, '/Knowledge-platform.com/%s"' % NEW)
        h2 = h2.replace('/Knowledge-platform.com/%s/' % old, '/Knowledge-platform.com/%s/' % NEW)
    h2 = re.sub(r'(data-wl="%s"[^>]*class="wlname">)Sneaky (Suburbia|Mambo)( - )' % re.escape(NEW),
                r'\1Sneaky Combo\3', h2)
    if h2 != h:
        wr(p, h2)
        nw += 1
        print('作品頁改', p.replace(SITE + '/', ''))
print('作品頁改 %d 頁' % nw)

# ── 3. 專輯頁 MAT/223：移除兩列 ──────────────────────────────
al = os.path.join(SITE, 'music/library/MAT/223/index.html')
h = rd(al)
got = 0
for old in OLD:
    link = '/Knowledge-platform.com/%s"' % old
    while link in h:
        i = h.find(link)
        s = h.rfind('<li>', 0, i)
        e = h.find('</li>', i)
        if s < 0 or e < 0:
            break
        e += 5
        h = h[:s] + h[e:]
        got += 1
if got:
    wr(al, h, tag_tolerance=0.9)
    print('專輯頁移除 %d 列' % got)

# ── 4. 索引 JSON ──────────────────────────────────────────────
olds = set(OLD)
for fn in ('lib-index.json', 'tree-lib.json', 'tree.json', 'search-index.json'):
    p = os.path.join(SITE, fn)
    d = json.load(open(p, encoding='utf-8'))

    def prune(o):
        cut = 0
        if isinstance(o, list):
            keep = []
            for x in o:
                hv = (x.get('h') if isinstance(x, dict) else None) or ''
                if isinstance(x, dict) and (
                        hv in olds or hv.rstrip('/') in olds
                        or hv in [o2.replace('music/', '') for o2 in olds]
                        or (x.get('p') or '').rstrip('/') in
                        ['../' + o2 + '/' for o2 in olds] + ['../' + o2 for o2 in olds]):
                    cut += 1
                    continue
                keep.append(x)
            o[:] = keep
            for x in o:
                cut += prune(x)
        elif isinstance(o, dict):
            for v in o.values():
                cut += prune(v)
        return cut
    c = prune(d)
    if fn == 'search-index.json':
        # 搜尋索引項目格式不同：{"t":..., "p":"../music/library/MAT/223/Sneaky-Mambo/"}
        keep = [e for e in d if not any((e.get('p') or '').startswith('../' + o2 + '/') for o2 in olds)]
        c += len(d) - len(keep)
        d = keep
    if c:
        if apply_:
            json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        log.append(p)
        print('%s 移除 %d 個節點' % (fn, c))

print('---', '已寫入' if apply_ else '預覽（加 --apply 才寫）', len(log), '個檔')
