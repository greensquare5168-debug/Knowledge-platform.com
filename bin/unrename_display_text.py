#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""unrename_display_text.py — 把網址改名誤改到的「顯示文字」還原回中文（孝瓏 2026-12-20 23:25 指示）
用法：python3 bin/unrename_display_text.py "舊顯示文字" "新網址段" [--apply]
做什麼（只動顯示文字；路徑／網址／id 不動）：
  1. html 內 >…< 之間的文字、title/h1、<span class="rn">、麵包屑文字、body data-show 以外的文字 → 新段換回舊字
  2. <title>、「｜圖書館音樂研究所」前後、「第N季／第N集」等組合字串照樣換回
  3. json 索引（site-names/tree/tree_editor/search-index/crumbs/site-rank/usage_order_rank）的「顯示名」欄位換回
     註：json 的 key 仍是新路徑（那是網址，不改）
  不改：href/src/data-src/url()/data-show/data-season/tree 的 "h"（路徑）欄
"""
import os, re, sys, json, urllib.parse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', '.aside-backup', '_admin', '.editor-backups', '.u4-shots'}

TEXT_RE = re.compile(r'>([^<>]*)<')
ATTR_KEEP = re.compile(r'(href|src|data-src|data-show|data-season|action|content)\s*=\s*"[^"]*"')


def restore_html(t, old, new):
    def fix_txt(m):
        s = m.group(1)
        if new in s:
            s = s.replace(new, old)
        return '>' + s + '<'
    return TEXT_RE.sub(fix_txt, t)


def restore_json(fname, data, old, new):
    """遞迴走 json：只換「顯示名」欄位（值是字串且含 new 的），不動 path 欄位"""
    PATH_KEYS = {'h', 'p', 'href', 'url', 'path', 'src'}
    changed = [0]

    def walk(o):
        if isinstance(o, dict):
            for k, v in list(o.items()):
                if isinstance(v, str):
                    if k in PATH_KEYS:
                        continue
                    if new in v:
                        o[k] = v.replace(new, old); changed[0] += 1
                else:
                    walk(v)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                if isinstance(v, str):
                    # 陣列裡的純字串：若是 url 樣式就不動
                    if v.startswith(('http', '/', '../')) or '/' in v and ' ' not in v:
                        continue
                    if new in v:
                        o[i] = v.replace(new, old); changed[0] += 1
                else:
                    walk(v)
    walk(data)
    return changed[0]


def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(2)
    old, new = sys.argv[1], sys.argv[2]
    apply = '--apply' in sys.argv
    n_html = n_json = 0
    for root, dnames, fnames in os.walk(BASE):
        dnames[:] = [x for x in dnames if x not in SKIP_DIRS]
        for fn in fnames:
            if not fn.endswith(('.html', '.json')):
                continue
            p = os.path.join(root, fn)
            try:
                t = open(p, encoding='utf-8').read()
            except Exception:
                continue
            if new not in t:
                continue
            if fn.endswith('.html'):
                t2 = restore_html(t, old, new)
                if t2 != t:
                    n_html += 1
                    if apply:
                        open(p, 'w', encoding='utf-8').write(t2)
            else:
                if os.path.basename(p) in ('site-names.json', 'tree.json', 'tree_editor.json',
                                           'search-index.json', 'crumbs.json', 'site-rank.json',
                                           'usage_order_rank.json'):
                    try:
                        data = json.loads(t)
                    except Exception:
                        continue
                    c = restore_json(fn, data, old, new)
                    if c:
                        n_json += 1
                        if apply:
                            json.dump(data, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    print('顯示文字還原 %s→%s：html %d 檔、json %d 檔' % (new, old, n_html, n_json))
    print('模式：', 'APPLY' if apply else 'DRY-RUN')


if __name__ == '__main__':
    main()
