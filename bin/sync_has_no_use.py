#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「（尚未發現使用作品）」提示自動同步（孝瓏 2026-12-19 交辦）

問題：曲目頁明明已列使用作品，卻還留著 <p class="muted has-no-use">（尚未發現使用作品）</p>
      例：music/library/NSF/259/Nash-2（夕暮れサバンナのキリン）有 YOYO 童話世界 EP06 的列，但上面還有那行。

規則（孝瓏定）：
  - 曲目頁「有使用作品」→ 不准有 has-no-use 那行（刪掉）
  - 曲目頁「沒有使用作品」→ 要有那行（沒有就補；插在 ytframe 那個 </ul> 之後）
  - 「有使用作品」判定跟 sync_marks.py 共用同一支函式 track_has_usage()（單一標準）

用法：
  python3 bin/sync_has_no_use.py --check
  python3 bin/sync_has_no_use.py --apply
  python3 bin/sync_has_no_use.py --apply --show NSF
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safe_html import safe_write
import sync_marks

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
NO_USE = '<p class="muted has-no-use">（尚未發現使用作品）</p>'
NO_USE_RE = re.compile(r'\s*(?:<li[^>]*class="[^"]*has-no-use[^"]*"[^>]*>\s*(.*?)</li>|<p[^>]*class="[^"]*has-no-use[^"]*"[^>]*>\s*(.*?)</p>)', re.S)


def is_reissue_page(h):
    """重複發行頁（2026-12-23 孝瓏：重複發行頁不顯示作品，原曲頁才要）
    → 這類頁不掛「尚未發現使用作品」那行。判定：有「重複發行」註記，或承重用曲目頁但無使用列。"""
    i = h.find('<h1>')
    if i < 0:
        return False
    body = h[i:]
    head = body.split('<ul class="entries">', 1)[0]
    return ('重複發行' in head) or ('Sonoton Vanguard 版' in head) or ('本頁為' in head and '版' in head)


def is_track_page(h):
    """曲目頁＝有 albumartist、沒有 albumhero（跟 sync_marks 同）"""
    return 'class="albumartist"' in h and 'class="albumhero"' not in h


def insert_after_yt(h, tag):
    """把 tag 插在 ytframe 那個 </ul> 之後；沒有 ytframe 就插在 srcframe div 之後；
    再沒有就插在 <div class="albumartist">…</div> 之後（＝本站曲目頁既有格式）"""
    m = re.search(r'class="ytframe".*?</ul>', h, re.S)
    if m:
        return h[:m.end()] + tag + h[m.end():]
    m = re.search(r'<div class="srcframe"[^>]*>(?:.*?</div>)?', h, re.S)
    if m:
        return h[:m.end()] + tag + h[m.end():]
    m = re.search(r'<div class="albumartist">.*?</div>', h, re.S)
    if m:
        return h[:m.end()] + tag + h[m.end():]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--show')
    a = ap.parse_args()
    if not (a.check or a.apply):
        a.check = True

    need_del, need_add, skipped_empty = [], [], []
    n_track = n_used = 0
    for p in glob.glob(os.path.join(ROOT, 'music', 'library', '**', 'index.html'), recursive=True):
        p = os.path.normpath(p)
        if a.show and a.show not in p:
            continue
        try:
            h = open(p, encoding='utf-8').read()
        except Exception:
            continue
        if not is_track_page(h):
            continue
        n_track += 1
        if is_reissue_page(h):
            # 重複發行頁：不顯示作品 → 有 has-no-use 就刪，不補
            if 'has-no-use' in h:
                need_del.append(p)
            continue
        has_use = sync_marks.track_has_usage(h)
        if has_use:
            n_used += 1
        has_tag = 'has-no-use' in h
        if has_use and has_tag:
            need_del.append(p)
        elif (not has_use) and (not has_tag):
            # 只補「有 ytframe／srcframe／albumartist 之一」的正常曲目頁；空殼頁（只有 h1+albumartist 沒内容）跳過
            if re.search(r'class="(ytframe|srcframe|srccap)"', h) or re.search(r'<div class="albumartist">[^<]*</div>\s*<ul class="entries">', h):
                need_add.append(p)
            else:
                skipped_empty.append(p)

    print(f'曲目頁 {n_track}｜有使用作品 {n_used}')
    print(f'① 有作品卻還掛「尚未發現使用作品」：{len(need_del)}')
    for p in need_del[:10]:
        print('   ', p.replace(ROOT + os.sep, '')[:90])
    if len(need_del) > 10:
        print(f'    …另有 {len(need_del) - 10} 筆')
    print(f'② 沒作品卻缺「尚未發現使用作品」：{len(need_add)}（空殼頁跳過 {len(skipped_empty)}）')
    for p in need_add[:10]:
        print('   ', p.replace(ROOT + os.sep, '')[:90])
    if len(need_add) > 10:
        print(f'    …另有 {len(need_add) - 10} 筆')

    if a.apply:
        d = 0
        for p in need_del:
            h = open(p, encoding='utf-8').read()
            new = NO_USE_RE.sub('', h)
            # 收掉殘留（可能出現多個或換行）
            new = re.sub(r'(?:<li[^>]*has-no-use[^>]*>.*?</li>|<p[^>]*has-no-use[^>]*>.*?</p>)', '', new, flags=re.S)
            if new != h:
                safe_write(p, new, tag_tolerance=0.0)
                d += 1
        ad = 0
        for p in need_add:
            h = open(p, encoding='utf-8').read()
            ins = insert_after_yt(h, NO_USE)
            if ins is None:
                continue
            safe_write(p, ins)
            ad += 1
        print(f'✅ 已修正：刪 {d} 頁、補 {ad} 頁')

    # 2026-12-19 21:24 孝瓏：「使用公司裡不用寫（尚未發現使用作品）」→ company 頁一律清掉
    comp = []
    for p in glob.glob(os.path.join(ROOT, 'music', 'company', '**', 'index.html'), recursive=True):
        try:
            h = open(p, encoding='utf-8').read()
        except Exception:
            continue
        if 'has-no-use' in h or '尚未發現使用作品' in h:
            comp.append(p)
    print(f'③ 使用公司頁殘留「尚未發現使用作品」：{len(comp)}')
    if a.apply:
        cc = 0
        for p in comp:
            h = open(p, encoding='utf-8').read()
            new = NO_USE_RE.sub('', h)
            new = re.sub(r'<p[^>]*muted[^>]*>（尚未發現使用作品）</p>', '', new)
            new = re.sub(r'\s*<li[^>]*has-no-use[^>]*>.*?</li>', '', new, flags=re.S)
            if new != h:
                safe_write(p, new, tag_tolerance=0.0)
                cc += 1
        print(f'   已清 {cc} 頁')
        if cc:
            need_del = need_del or [p]
    sys.exit(1 if (need_del or need_add or comp) else 0)


if __name__ == '__main__':
    main()
