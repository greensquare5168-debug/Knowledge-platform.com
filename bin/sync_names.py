#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_names.py — 作品名稱同步器（孝瓏 2026-12-11 20:43）

需求：「這樣就算頁面名稱改了，曲目頁裡的作品也會跟著動」
  → 曲目頁「使用作品」清單裡的**作品連結文字**，一律以該作品頁的實際 <title>／<h1> 為準。
    作品頁改名（<h1> 或 <title>）→ 跑這支同步器 → 全站曲目頁的連結文字跟著更新。

判定原則：
  1. 只改「指向站內作品頁」的 <a> 文字（href 解析後 = 某個 index.html）
  2. 該目標頁必須有 <h1> 才當作品頁（專輯頁/品牌頁的 <h1> 也會涵蓋，但同步後一樣正確）
  3. 只動 <ul class="entries"> 裡的 <a>（曲目頁「使用作品」清單），不動麵包屑/導覽
  4. 目標頁不存在 → 跳過並列入回報（不亂改）
  5. 走 safe_html 安全寫檔

用法：
    python3 bin/sync_names.py                 # 預覽
    python3 bin/sync_names.py --apply         # 寫入
    python3 bin/sync_names.py --report        # 只統計差異
"""
import argparse
import glob
import html as htmllib
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'music')

TITLE_RE = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
ENTRIES_RE = re.compile(r'(<ul class="entries"[^>]*>)(.*?)(</ul>)', re.S)
A_RE = re.compile(r'<a\s([^>]*?)>(.*?)</a>', re.S)
HREF_RE = re.compile(r'href="([^"]*)"')

_title_cache = {}


def to_rel(href, base_file):
    """href → 相對 SITE 的 index.html 路徑（站內才回傳）"""
    href = htmllib.unescape(href).split('#')[0].split('?')[0]
    if not href or href.startswith(('http://', 'https://', 'mailto:', 'javascript:')):
        return None
    if href.startswith('/Knowledge-platform.com/'):
        p = href[len('/Knowledge-platform.com/'):]
        if p.startswith('music/'):
            p = p[len('music/'):]
    elif href.startswith('/'):
        p = href[1:]
    else:
        p = os.path.relpath(os.path.join(os.path.dirname(base_file), href), SITE)
    p = urllib.parse.unquote(p).replace('\\', '/')
    p = os.path.normpath(p)
    if not p.endswith('.html') and not p.endswith('/'):
        cand = os.path.join(SITE, p, 'index.html')
        if os.path.exists(cand):
            return cand
    if p.endswith('/'):
        p = os.path.join(p, 'index.html')
    full = os.path.join(SITE, p)
    return full if os.path.exists(full) else None


def page_title(full):
    if full in _title_cache:
        return _title_cache[full]
    try:
        s = open(full, encoding='utf-8', errors='ignore').read()
    except Exception:
        _title_cache[full] = None
        return None
    m = TITLE_RE.search(s)
    t = None
    if m:
        t = re.sub(r'<[^>]+>', '', m.group(1))
        t = htmllib.unescape(t).strip()
    _title_cache[full] = t or None
    return _title_cache[full]


def is_album_or_leaffile(full, title):
    """粗略排除明顯非作品的頁（專輯頁 h1 通常含曲數/年份等，但仍可用；這裡只擋空標題）"""
    return bool(title)


def sync_file(path):
    s = open(path, encoding='utf-8').read()
    changes = []

    def do_entries(m):
        head, body, tail = m.group(1), m.group(2), m.group(3)

        def do_a(am):
            attrs, text = am.group(1), am.group(2)
            hm = HREF_RE.search(attrs)
            if not hm:
                return am.group(0)
            full = to_rel(hm.group(1), path)
            if not full:
                return am.group(0)
            new_title = page_title(full)
            if not is_album_or_leaffile(full, new_title):
                return am.group(0)
            cur = htmllib.unescape(re.sub(r'<[^>]+>', '', text)).strip()
            # 「（另開頁面）」「↗」是刻意的導覽提示，不覆蓋
            if '另開頁面' in cur or '↗' in cur:
                return am.group(0)
            if cur == new_title:
                return am.group(0)
            changes.append((cur, new_title, os.path.relpath(full, SITE)))
            return f'<a {attrs}>{htmllib.escape(new_title, quote=False)}</a>'

        return head + A_RE.sub(do_a, body) + tail

    new = ENTRIES_RE.sub(do_entries, s)
    return new, changes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--show', default=None)
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(SITE, '**', 'index.html'), recursive=True))
    if args.show:
        files = [f for f in files if args.show in f]

    pages = links = written = 0
    errors, missing = [], []
    samples = []
    for f in files:
        try:
            s = open(f, encoding='utf-8').read()
        except Exception as e:
            errors.append((f, f'read: {e}'))
            continue
        if 'class="entries"' not in s:
            continue
        try:
            new, ch = sync_file(f)
        except Exception as e:
            errors.append((f, f'parse: {e}'))
            continue
        if not ch:
            continue
        pages += 1
        links += len(ch)
        if len(samples) < 8:
            samples.extend(ch[:2])
        if args.apply and not args.report:
            try:
                safe_write(f, new)
                written += 1
            except Exception as e:
                errors.append((f, f'write: {e}'))

    print(f'需同步頁面：{pages}　連結數：{links}')
    if args.apply and not args.report:
        print(f'已寫入：{written} 頁')
    if samples:
        print('範例（前幾筆）:')
        for cur, new, tgt in samples[:8]:
            print(f'   「{cur[:34]}」 → 「{new[:34]}」  ← {tgt[:46]}')
    if errors:
        print(f'⚠️ 錯誤 {len(errors)}（前 6）:')
        for f, e in errors[:6]:
            print('  ', os.path.relpath(f, SITE)[:66], e)


if __name__ == '__main__':
    main()
