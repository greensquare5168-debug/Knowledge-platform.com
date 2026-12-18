#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""專輯頁／品牌頁列上的曲名＋作者 → 與曲目頁一致（孝瓏 2026-12-15：「專輯頁和曲目頁的曲名和作者要連動」）

規則：專輯頁（albumlist 的每一列）的
        <span class="rn">曲名<span class="rnsub">作者</span></span>
      一律改成該列連到的曲目頁裡面的 <h1> 與 <div class="albumartist">（解 HTML entity、去標籤）。
      曲目頁是正本；專輯頁列只是顯示。
另有兩種破資料（本次一併修）：
  ① 曲目頁 h1 被整段 `<a href=…>曲名` 寫成文字（x-series 84、bruton 15）→ 把 h1/albumartist 還原成純文字
  ② 曲目頁 h1 殘留未解析的 &lt;
用法：python3 bin/sync_track_names.py --check | --apply
"""
import os, re, sys, html, urllib.parse
from collections import Counter

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = 'library-music-lab'


def txt(s):
    s = re.sub(r'<[^>]+>', '', s)
    return html.unescape(s).strip()


def resolve(dp, href):
    path = href.split('?')[0].split('#')[0]
    if path.startswith('/Knowledge-platform.com/'):
        fp = path[len('/Knowledge-platform.com/'):]
    else:
        fp = os.path.relpath(os.path.normpath(os.path.join(dp, path)), SITE)
    fp = urllib.parse.unquote(fp).rstrip('/')
    if fp.endswith('.html'):
        return fp
    return fp + '/index.html'


def fix_track_page(p):
    """曲目頁 h1/albumartist 被寫成 <a href=…> 文字 → 還原純文字"""
    h = open(p, encoding='utf-8').read()
    ch = False
    m = re.search(r'<h1>(&lt;a [\s\S]*?)</h1>', h)
    if m:
        raw = html.unescape(m.group(1))
        t = re.sub(r'<[^>]+>', '', raw).strip()
        h = h[:m.start()] + '<h1>' + html.escape(t, quote=False).replace('"', '&quot;') + '</h1>' + h[m.end():]
        ch = True
    m2 = re.search(r'<div class="albumartist">([\s\S]*?)</div>', h)
    if m2 and '</a>' in m2.group(1):
        t = re.sub(r'<[^>]+>', '', m2.group(1)).strip()
        h = h[:m2.start(1)] + html.escape(t, quote=False) + h[m2.end(1):]
        ch = True
    if ch:
        open(p, 'w', encoding='utf-8').write(h)
    return ch


def main():
    apply = '--apply' in sys.argv
    st = Counter()
    for dp, ds, fs in os.walk(os.path.join(SITE, LIB)):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if 'class="albumlist"' not in h:
            continue
        # 先把曲目頁的破資料修好（只修一次即可）
        out = []
        pos = 0
        for m in re.finditer(r'<li><a class="row" href="([^"]+)">([\s\S]*?)</a></li>', h):
            href, inner = m.groups()
            tm = re.search(r'(<span class="rn">)([\s\S]*?)(<span class="rnsub">([\s\S]*?)</span>)?(</span>)', inner)
            if not tm:
                continue
            tp = resolve(dp, href)
            if not os.path.isfile(tp):
                st['missing'] += 1
                continue
            th = open(tp, encoding='utf-8', errors='ignore').read()
            h1 = re.search(r'<h1>([\s\S]*?)</h1>', th)
            art = re.search(r'<div class="albumartist">([\s\S]*?)</div>', th)
            if not h1:
                continue
            new_t = txt(h1.group(1))
            new_a = txt(art.group(1)) if art else ''
            cur_t = html.unescape(txt(tm.group(2) or ''))
            cur_a = html.unescape(txt(tm.group(4) or ''))
            # 跳過曲目頁本身還是破的（先修）
            if '&lt;' in h1.group(1):
                if apply:
                    fix_track_page(tp)
                    th = open(tp, encoding='utf-8', errors='ignore').read()
                    h1 = re.search(r'<h1>([\s\S]*?)</h1>', th)
                    art = re.search(r'<div class="albumartist">([\s\S]*?)</div>', th)
                    new_t = txt(h1.group(1)); new_a = txt(art.group(1)) if art else ''
                else:
                    st['broken_track'] += 1
                    continue
            if cur_t == new_t and cur_a == new_a:
                st['ok'] += 1
                continue
            st['fix'] += 1
            new_sub = '<span class="rnsub">%s</span>' % html.escape(new_a, quote=False) if new_a else ''
            rep = '<span class="rn">%s%s</span>' % (html.escape(new_t, quote=False), new_sub)
            out.append((m.start(), m.end(), rep, href))
        if out and apply:
            for s, e, rep, href in reversed(out):
                # 只換 rn 區塊（用整段 li 定位重新組）
                seg = h[s:e]
                tm = re.search(r'<span class="rn">[\s\S]*?</span>(?=\s*<span class="mark|\s*</a>|<span class="fresh|\s*<span class="srcb|\s*<span class="muted)', seg)
                # simpler: replace from `<span class="rn">` up to the matching end of rnsub+span
                m2 = re.search(r'(<span class="rn">[\s\S]*?)(<span class="mark|<span class="go|<span class="srcb|<span class="muted|</a>)', seg)
                if m2:
                    seg2 = seg[:m2.start(1)] + rep + seg[m2.end(1):]
                    h = h[:s] + seg2 + h[e:]
                else:
                    st['norn'] += 1
            open(p, 'w', encoding='utf-8').write(h)
    print(dict(st))


if __name__ == '__main__':
    main()
