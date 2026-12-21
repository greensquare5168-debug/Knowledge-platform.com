#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_wl_row.py — 作品頁曲目列「曲名 - 作者」＋「（編號 專輯名）」＋「↗ 同曲」三件套同步器
（2026-12-19 孝瓏：「加入同步器，『曲目 - 作者』和(編號 專輯名)箭頭要同時在一起，除非還沒建曲目頁」）

規則（只動作品頁＝有 data-wl 的曲目列 <li>）：
  1. 該曲目頁已建立（worklinks.json 有這首）→ 三件套必須同時存在，缺哪個補哪個：
       <a href=外部網址 target=_blank rel=noopener data-wl=曲目頁 class="wlname">曲名 - 作者</a>
       <span class="lbl">（編號 專輯名）</span>
       <a class="same" href="/Knowledge-platform.com/<曲目頁>" title="查看同曲" style="…">↗</a>
     括號必須是 <span class="lbl">、箭頭必須指向「同一個」曲目頁（不是 -2 或別首）。
  2. 曲目頁還沒建（data-wl 不在 worklinks.json，或根本沒有 data-wl）→ 不補括號、不補箭頭。
  3. 裸字括號（不是 span.lbl，例：</a>（MAT-122 Kids））→ 包成 span.lbl。

用法：python3 bin/sync_wl_row.py            # 預覽（只列統計＋前幾例）
     python3 bin/sync_wl_row.py --apply    # 寫入（走 safe_html）
     python3 bin/sync_wl_row.py --check    # 有要修 → exit 1（給 publish 前檢查）
"""
import os, re, sys, html, json, urllib.parse
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'.git', '.aside-backup', '_admin', '.editor-backups'}
LI_RE = re.compile(r'<li[^>]*>(?:(?!</li>).)*?</li>', re.S)
WL_A_RE = re.compile(r'<a\b[^>]*\bdata-wl="[^"]*"[^>]*>.*?</a>', re.S)
SAME_RE = re.compile(r'<a\b[^>]*class="same"[^>]*>.*?</a>', re.S)
LBL_RE = re.compile(r'<span class="lbl">[^<]*</span>')
BARE_LBL_RE = re.compile(r'(?<=</a>)(\s*)（([^（）<>]{1,80})）')
SAME_STYLE = 'margin-left:6px;font-size:15px;line-height:1;color:#8a97a8;text-decoration:none'
SAME_TITLE = '查看同曲'


def norm_key(k):
    k = html.unescape(k or '').strip().strip('/')
    k = urllib.parse.unquote(k)
    if k.endswith('/index.html'):
        k = k[:-11]
    return k


def same_anchor(k):
    return ('<a class="same" href="/Knowledge-platform.com/%s" title="%s" style="%s">↗</a>'
            % (html.escape(k, quote=True), SAME_TITLE, SAME_STYLE))


def fix_li(li, WL, st, ex=None):
    m = WL_A_RE.search(li)
    if not m:
        return li
    k = norm_key(re.search(r'data-wl="([^"]*)"', m.group(0)).group(1))
    rec = WL.get(k)
    if not rec:
        st['no_track_page'] += 1          # 還沒建曲目頁 → 不動
        return li
    name, lbl = rec[1] or '', rec[2] or ''
    new = li
    # ⓪ 主連結 href（外部網址）＝ worklinks.json 正本（＝曲目頁 ytframe/srcframe 的網址）
    #    2026-12-21 孝瓏：「外部連結應該跟曲目頁的外部連結連動，加入同步器」
    a = WL_A_RE.search(new)
    if a and rec[0]:
        old = a.group(0)
        hm = re.search(r'href="([^"]*)"', old)
        if hm and html.unescape(hm.group(1)).strip() != html.unescape(rec[0]).strip():
            st['href'] += 1
            fixed = old[:hm.start()] + 'href="%s"' % html.escape(rec[0], quote=True) + old[hm.end():]
            new = new[:a.start()] + fixed + new[a.end():]
            if ex is not None and len(ex) < 5:
                ex.append(('href', k, html.unescape(hm.group(1))[:60] + ' → ' + rec[0][:60]))
    # ① 主連結文字（曲名 - 作者）＝ worklinks.json 正本
    a = WL_A_RE.search(new)
    old = a.group(0)
    body = re.sub(r'^<a\b[^>]*>|</a>$', '', old, flags=re.S)
    if name and html.unescape(body).strip() != html.unescape(name).strip():
        st['name'] += 1
        fixed = re.sub(r'>.*</a>$', '>' + html.escape(name, quote=False) + '</a>', old, count=1, flags=re.S)
        new = new[:a.start()] + fixed + new[a.end():]
        if ex is not None and len(ex) < 5:
            ex.append(('name', k, html.unescape(body)[:40]))
    # ② 裸字括號 → span.lbl
    a = WL_A_RE.search(new)
    bm = BARE_LBL_RE.search(new, a.end())
    if bm and not LBL_RE.match(new, bm.end()):
        st['bare_lbl'] += 1
        new = new[:bm.start()] + '<span class="lbl">（%s）</span>' % bm.group(2) + new[bm.end():]
    # ③ 括號（span.lbl）
    a = WL_A_RE.search(new)
    lm = LBL_RE.search(new, a.end())
    if lbl:
        if lm:
            cur = html.unescape(re.sub(r'<[^>]+>', '', lm.group(0))).strip()
            if cur != lbl.strip():
                st['lbl'] += 1
                new = new[:lm.start()] + '<span class="lbl">%s</span>' % html.escape(lbl) + new[lm.end():]
        else:
            sm = SAME_RE.search(new, a.end())
            pos = sm.start() if sm else new.rfind('</li>')
            new = new[:pos] + '<span class="lbl">%s</span>' % html.escape(lbl) + new[pos:]
            st['lbl_add'] += 1
            if ex is not None and len(ex) < 5:
                ex.append(('lbl_add', k, lbl))
    # ④ 箭頭 ↗（必須指向同一個曲目頁）
    a = WL_A_RE.search(new)
    sm = SAME_RE.search(new, a.end())
    want = same_anchor(k)
    if sm:
        cur = sm.group(0)
        href = (re.search(r'href="([^"]*)"', cur) or [None, ''])[1]
        ok = norm_key(href.replace('/Knowledge-platform.com/', '')) == k and '>↗</a>' in cur
        if not ok:
            st['same'] += 1
            new = new[:sm.start()] + want + new[sm.end():]
            if ex is not None and len(ex) < 5:
                ex.append(('same_href', k, href[:60]))
    else:
        lm = LBL_RE.search(new, a.end())
        pos = lm.end() if lm else new.rfind('</li>')
        new = new[:pos] + want + new[pos:]
        st['same_add'] += 1
        if ex is not None and len(ex) < 5:
            ex.append(('same_add', k, ''))
    return new


def main():
    apply = '--apply' in sys.argv
    check = '--check' in sys.argv
    WL = json.load(open(os.path.join(SITE, 'worklinks.json'), encoding='utf-8'))
    st = Counter()
    ex = []
    pages = 0
    for dp, ds, fs in os.walk(SITE):
        ds[:] = [d for d in ds if d not in SKIP and not d.startswith('.')]
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if 'data-wl' not in h:
            continue
        out = LI_RE.sub(lambda m: fix_li(m.group(0), WL, st, ex), h)
        if out != h:
            pages += 1
            if apply:
                if safe_write:
                    safe_write(p, out)
                else:
                    open(p, 'w', encoding='utf-8').write(out)
    print('sync_wl_row', dict(st), 'pages_to_fix', pages)
    for e in ex:
        print('   例:', e)
    if check and pages:
        sys.exit(1)


if __name__ == '__main__':
    main()
