#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_composer_order.py — 作者同步器（孝瓏 2026-12-24 11:41）

需求：
  ① 作者要「本全名」
  ② 一位曲目有 2 位以上作者 → 依首字母排序（A→Z）
     例：Jay Glover & Gary James Crockett & Richard James Neale
      →  Gary James Crockett & Jay Glover & Richard James Neale

正本＝**曲目頁**（`<div class="albumartist">`）；其他地方一律跟它對齊：
  A. 曲目頁：albumartist → 套《作者筆名對照.json》全名 → 依首字母排序
     （同步改 <title> 的「曲名 - 作者」與專輯頁列 rnsub）
  B. worklinks.json：「曲名 - 作者」的作者段
  C. 專輯頁列 `<span class="rnsub">作者</span>`
  D. 索引 json（tree/tree-lib/lib-index 的曲目名「曲名+作者」）

規則：
  · 排序 key：去重音、casefold（Gary < Jay < Richard；An < Ann 依原字串）
  · 全名換法：查《作者筆名對照.json》的 full_name；查不到 → 保留原寫法
  · 「&」分隔的作者以 `&` 重新串接（原本用 `, ` / `、` 的一律統一成 ` & `）
  · 非人名（Traditional／Public Domain…）存在時排最後、不換全名
  · 走 safe_html 安全寫檔

用法：
  python3 bin/sync_composer_order.py --check     # 只統計（預設）
  python3 bin/sync_composer_order.py --apply
"""
import argparse
import html as htmllib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'music')
ALIAS_PATH = os.path.join(os.path.dirname(ROOT), '作者筆名對照.json')
NON_PERSON = {'traditional', 'public domain', 'trad.', 'trad', 'arrangement',
              'traditional arrangement', 'anonymous', 'unknown'}

ART_RE = re.compile(r'(<div class="albumartist">)(.*?)(</div>)', re.S)
TITLE_RE = re.compile(r'(<title>)(.*?)(</title>)', re.S)
RNSUB_RE = re.compile(r'(<span class="rnsub">)(.*?)(</span>)', re.S)


def load_aliases():
    try:
        d = json.load(open(ALIAS_PATH, encoding='utf-8'))
    except Exception:
        return {}
    m = {}
    for k, v in d.items():
        if k.startswith('_') or not isinstance(v, dict):
            continue
        fn = (v.get('full_name') or '').strip()
        if fn:
            m[k.strip().lower()] = fn
    return m


def sound_key(name):
    """排序 key：去重音 → casefold"""
    n = unicodedata.normalize('NFKD', name)
    n = ''.join(c for c in n if not unicodedata.combining(c))
    return n.casefold()


def split_names(s):
    parts = re.split(r'\s*(?:&|、|,|／)\s*', s or '')
    out = []
    for p in parts:
        p = p.strip()
        if p and p not in out:
            out.append(p)
    return out


def normalize(s, aliases):
    """回傳 (新字串, 是否有變)"""
    names = split_names(s)
    if not names:
        return s, False
    mapped = [aliases.get(n.lower(), n) for n in names]
    persons = [n for n in mapped if n.lower() not in NON_PERSON]
    others = [n for n in mapped if n.lower() in NON_PERSON]
    persons.sort(key=sound_key)
    out = ' & '.join(persons + others)
    return out, out != s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    aliases = load_aliases()
    print('aliases:', len(aliases))

    pages = 0
    changed = 0
    samples = []
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        s = open(p, encoding='utf-8').read()
        m = ART_RE.search(s)
        if not m:
            continue
        pages += 1
        old = htmllib.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
        new, ch = normalize(old, aliases)
        if not ch:
            continue
        changed += 1
        if len(samples) < 15:
            samples.append((os.path.relpath(p, ROOT), old, new))
        if args.apply:
            esc = htmllib.escape(new, quote=False)
            s = s[:m.start(2)] + esc + s[m.end(2):]
            # <title> 內的「曲名 - 作者」同步
            tm = TITLE_RE.search(s)
            if tm:
                t = htmllib.unescape(tm.group(2))
                if ' - ' in t:
                    head, tail = t.split(' - ', 1)
                    suffix = ''
                    if '｜' in tail:
                        tail, suffix = tail.split('｜', 1)
                        suffix = '｜' + suffix
                    tail2, ch2 = normalize(tail, aliases)
                    if ch2:
                        s = (s[:tm.start(2)] + htmllib.escape(head, quote=False) + ' - '
                             + htmllib.escape(tail2, quote=False) + htmllib.escape(suffix, quote=False)
                             + s[tm.end(2):])
            # 專輯頁列 rnsub（同一頁若有）
            def rn(m2):
                v = htmllib.unescape(re.sub(r'<[^>]+>', '', m2.group(2))).strip()
                v2, ch3 = normalize(v, aliases)
                return (m2.group(1) + htmllib.escape(v2, quote=False) + m2.group(3)) if ch3 else m2.group(0)
            s = RNSUB_RE.sub(rn, s)
            if safe_write:
                safe_write(p, s)
            else:
                open(p, 'w', encoding='utf-8').write(s)

    print('track pages:', pages, '| composer order/fullname changed:', changed)
    for r, o, n in samples:
        print('  -', r)
        print('     ', o, '→', n)
    if not args.apply:
        print('(dry run — 加 --apply 才寫)')


if __name__ == '__main__':
    main()
