#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""作品頁曲目列 → 共用正本（data-wl）遷移器（2026-12-17 孝瓏定案）

孝瓏原話：「作品頁中，所有『曲目 - 作者(編號 專輯名)箭頭』的部分，相同曲目應該像頁眉一樣共用，除了位置不同」

做法（＝頁眉同一套：頁面只留資料指標，字與網址由 JS 注入）：
  1. 作品頁每個曲目列 <li> → 
       <li class="…"><留著 unit / role / 其他節點><a href="#" data-wl="曲目頁相對路徑" class="wlname">曲名 - 作者</a><span class="lbl">（編號 專輯名）</span><a class="same" href="/Knowledge-platform.com/…/" …>↗</a></li>
     （文字塞「現值」當 fallback，JS 載入後用 worklinks.json 覆寫 → 沒 JS 也看得到）
  2. 所有頁尾（</body> 前）加 <script src="…/worklinks.js"></script>
  3. 正本 = worklinks.json（bin/gen_worklinks.py 產生）；改曲目頁視窗 → 重跑 gen + JS 自動全站同步。

⚠️ 只改「作品頁」（有 <div class="unit"> 的頁）；曲目頁（library）不動。
用法：python3 bin/migrate_worklinks.py --check | --apply
"""
import os, re, sys, html, json, urllib.parse
from collections import Counter

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'.git', '.aside-backup', '_admin', '.editor-backups'}
WL = json.load(open(os.path.join(SITE, 'worklinks.json'), encoding='utf-8'))
SAME_RE = re.compile(r'<a[^>]*class="same"[^>]*>|href="[^"]+"[^>]*class="same"')
TB_RE = re.compile(r'(\s*)<a\b[^>]*>([^<]*)</a>')


def key_of(u):
    u = html.unescape(u).split('#')[0].split('?')[0]
    if not u.startswith('/Knowledge-platform.com/'):
        return None
    return urllib.parse.unquote(u).split('/Knowledge-platform.com/')[1].strip('/')


def script_src(rel):
    d = os.path.dirname(rel)
    depth = 0 if d in ('', '.') else len(d.split(os.sep))
    return '../' * depth + 'worklinks.js?v=20261217a'


def main():
    apply = '--apply' in sys.argv
    st = Counter()
    for dp, ds, fs in os.walk(SITE):
        ds[:] = [d for d in ds if d not in SKIP and not d.startswith('.')]
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        rel = os.path.relpath(p, SITE)
        h = open(p, encoding='utf-8', errors='ignore').read()
        if 'class="same"' not in h:
            continue
        st['pages'] += 1
        out = h

        def do_li(m):
            li = m.group(0)
            sms = list(SAME_RE.finditer(li))
            if not sms:
                return li
            # 每列可有多組（逗號分隔）；逐組找 same 前那段曲目連結
            pos = 0
            new = ''
            changed = False
            for sm in sms:
                u = ''
                mm = re.search(r'href="([^"]+)"', sm.group(0))
                if mm:
                    u = mm.group(1)
                k = key_of(u) if u else None
                if not k or k not in WL:
                    st['nokey'] += 1
                    new += li[pos:sm.end()]
                    pos = sm.end()
                    continue
                # 這段（上一個 same 結束 → 本次 same 開始）裡找「曲目連結」
                seg = li[pos:sm.start()]
                # 找最後一個含 https 的 <a>
                anchors = list(TB_RE.finditer(seg))
                a = None
                for x in anchors:
                    if 'href' in x.group(0) and 'http' in x.group(0):
                        a = x
                # 沒有曲目連結（＝重複出現的 same：同列同曲第二次）→ 整組「括號＋箭頭」砍掉
                if not a:
                    new += re.sub(r'\s*<span class="lbl">[^<]*</span>\s*$', '', li[pos:sm.start()])
                    pos = sm.end()
                    st['dup_row'] += 1
                    continue
                rec = WL[k]
                old = a.group(0)
                if 'data-wl' in old:
                    new += li[pos:sm.end()]
                    pos = sm.end()
                    continue
                # 重建 anchor：保留 target/rel，加 data-wl/class（href/文字用正本值 → 無 JS 也對）
                href = html.escape(rec[0] or '#', quote=True)
                nm = html.escape(rec[1] or '')
                na = '<a href="%s" target="_blank" rel="noopener" data-wl="%s" class="wlname">%s</a>' % (
                    href, html.escape(k, quote=True), nm)
                new += li[pos:a.start()] + na + li[a.end():sm.end()]
                pos = sm.end()
                changed = True
                st['rows'] += 1
            new += li[pos:]
            return new if changed else li

        out2 = re.sub(r'<li[^>]*>(?:(?!</li>).)*?</li>', do_li, out, flags=re.S)
        # ② 頁尾加 worklinks.js
        if 'worklinks.js' not in out2:
            src = script_src(rel)
            if '</body>' in out2:
                out2 = out2.replace('</body>', '<script src="%s"></script>\n</body>' % src, 1)
                st['script_pages'] += 1
        if out2 != out and apply:
            open(p, 'w', encoding='utf-8').write(out2)
            st['written'] += 1
    print(dict(st))


if __name__ == '__main__':
    main()
