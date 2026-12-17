#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_work_lbl.py — 作品頁曲目列括號清理（2026-12-16 改版：作品頁不放專輯括號）
（孝瓏 2026-12-16：「作品頁裡的曲目 - 作者後面的括號專輯應該跟曲目頁的『編號 專輯名』連動」）

正本＝曲目頁麵包屑最後那段（例 `JPX-04 Amusement Park`、`BR-183 Comic Cuts 2`、`MAT-122 Kids`）。
作品頁每一列：<a …>曲名 - 作者</a><span class="lbl">（專輯名）</span><a class="same" href="曲目頁">↗</a>
 → 把 lbl 改成「（麵包屑專輯名）」。沒有 lbl 就補上（插在 </a> 與 <a class="same" 之間）。

保護（不覆蓋）：
  - 片頭曲／片尾曲 等非專輯的標記（值不是任何專輯名、且含中文者）
  - 找不到曲目頁或麵包屑沒有專輯層（少數頁）→ 跳過

用法：python3 bin/sync_work_lbl.py --check | --apply | --report
"""
import os, re, sys, html, glob, urllib.parse
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = 'library-music-lab'
CRUMB_RE = re.compile(r'<div class="crumb">([\s\S]*?)</div>')
A_RE = re.compile(r'<a[^>]*>([^<]*)</a>')
LI_RE = re.compile(r'(<li[^>]*>\s*<a href="([^"]+)"[^>]*>([\s\S]*?)</a>)(\s*<span class="lbl">[^<]*</span>)?(\s*<a class="same" href="([^"]+)")')
NON_ALBUM = ('（片頭曲）', '（片尾曲）', '（片頭音樂）', '（片尾音樂）')


def album_of(ptrack):
    """曲目頁 → 所屬專輯「編號 專輯名」（麵包屑倒數第二段）"""
    try:
        h = open(ptrack, encoding='utf-8', errors='ignore').read()
    except Exception:
        return None
    m = CRUMB_RE.search(h)
    if not m:
        return None
    parts = [html.unescape(x).strip() for x in A_RE.findall(m.group(1))]
    if len(parts) < 3:
        return None
    name = parts[-2].strip('/ ').strip()
    return name or None


def to_file(same, file):
    href = html.unescape(same).split('#')[0].split('?')[0]
    if href.startswith('/Knowledge-platform.com/'):
        p = href[len('/Knowledge-platform.com/'):]
    elif href.startswith('/'):
        p = href[1:]
    else:
        p = os.path.relpath(os.path.join(os.path.dirname(file), href), SITE)
    p = urllib.parse.unquote(p).replace('\\', '/')
    if p.endswith('/'):
        p += 'index.html'
    if not p.endswith('.html'):
        p += '/index.html'
    return os.path.normpath(os.path.join(SITE, p))


_alb = {}


def get_alb(pt):
    if pt not in _alb:
        _alb[pt] = album_of(pt) if os.path.isfile(pt) else None
    return _alb[pt]


def main():
    apply = '--apply' in sys.argv
    st = Counter(); samples = []
    for dp, ds, fs in os.walk(os.path.join(SITE, LIB)):
        if '圖書館音樂' in dp or 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if '<div class="unit' not in h:
            continue  # 只改作品頁
        changes = []

        def do_li(m):
            head, href, text, lbl, samewrap, same = m.groups()
            pt = to_file(same, p)
            alb = get_alb(pt)
            if not alb:
                st['no_album'] += 1
                return m.group(0)
            want = '（%s）' % alb
            cur = html.unescape(re.sub(r'<[^>]+>', '', lbl)).strip() if lbl else None
            if cur is not None and re.fullmatch(r'（[A-Za-z0-9][^（）]*）', cur):
                # 2026-12-16 孝瓏定案（第二次）：作品頁曲目後括號＝專輯名稱，要放回；曲目頁的段落標記不動
                st['album_lbl'] += 1
                if cur == want:
                    st['ok'] += 1
                    return m.group(0)
                changes.append((m.start(), m.end(), '%s<span class="lbl">%s</span>%s' % (head, want, samewrap)))
                return '%s<span class="lbl">%s</span>%s' % (head, want, samewrap)
            if cur == want:
                st['ok'] += 1
                return m.group(0)
            if cur in NON_ALBUM:
                st['special'] += 1
                return m.group(0)
            if cur and not re.search(r'[A-Za-z0-9]', cur):
                # 中文段落標記誤放作品頁 → 改回專輯（孝瓏 12/16：小白熊鑽油平台 應改 JPX-04 Amusement Park）
                st['fix_mark'] += 1
            elif cur is None:
                st['add'] += 1
            else:
                st['fix'] += 1
            if len(samples) < 25:
                samples.append((cur, want, os.path.relpath(pt, SITE)[-50:]))
            new = '%s<span class="lbl">%s</span>%s' % (head, want, samewrap)
            changes.append((m.start(), m.end(), new))
            return new

        new_h = LI_RE.sub(do_li, h)
        if changes and apply:
            safe_write(p, new_h)
    print(dict(st))
    for s in samples:
        print('  ', s)


if __name__ == '__main__':
    main()
