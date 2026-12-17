#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全站頁眉統一轉換（2026-12-07）
把各頁面「寫死的 <header class="site-head">…</header>」換成
  <div id="u4h"></div><script src="<loader路徑>"></script>
之後頁眉只由 Knowledge-platform.com/header.html 一份控制。

用法：
  python3 unify_header.py --dir <站台根目錄> --loader <loader 的絕對網址>
  python3 unify_header.py --dir ... --loader ... --apply   # 真正寫入
"""
import os, re, sys, argparse

HDR_RE = re.compile(r'<header\s+class="site-head"[^>]*>.*?</header>', re.S)
SKIP_DIRS = {'.git', '.aside-backup', '.editor-backups', '_admin'}
# 不動的頁：header.html 本身（正本）、登入/註冊/會員中心（頁眉由 app.js 動態接管，避免行為改變）
SKIP_FILES = {'header.html', 'login.html', 'setup-members.html', 'member.html', 'admin.html', 'admin-edit.html'}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--loader', required=True, help='header-loader.js 的完整網址')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()

    root = os.path.abspath(a.dir)
    snippet = '<div id="u4h"></div>\n<script src="%s"></script>' % a.loader

    changed = skipped = nohdr = 0
    samples = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if not fn.lower().endswith('.html'):
                continue
            if fn in SKIP_FILES:
                skipped += 1
                continue
            p = os.path.join(dp, fn)
            try:
                s = open(p, encoding='utf-8', errors='surrogateescape').read()
            except Exception:
                skipped += 1; continue
            m = HDR_RE.search(s)
            if not m:
                # 已經有 u4h 就算了
                if 'id="u4h"' in s:
                    skipped += 1
                else:
                    nohdr += 1
                continue
            old = m.group(0)
            # 保留 header 之後緊接的 sidebtns（若有），不要吃掉
            new = snippet
            s2 = s[:m.start()] + new + s[m.end():]
            if len(samples) < 5:
                samples.append((os.path.relpath(p, root), old[:120].replace('\n',' ')))
            if a.apply:
                with open(p, 'w', encoding='utf-8', errors='surrogateescape') as f:
                    f.write(s2)
            changed += 1

    print('changed=%d skipped=%d no_header=%d apply=%s' % (changed, skipped, nohdr, a.apply))
    for rel, o in samples:
        print('  sample:', rel, '|', o[:80])

if __name__ == '__main__':
    main()
