#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_crumbs.py — 產生「麵包屑共用表」 crumbs.json（2026-12-19 孝瓏定案）

目的
----
麵包屑裡「同樣的區塊」只定義一份：音樂圖書館 / Nash / NS-F224 Animation / 曲名 …
每個區塊 = 一個站目錄（例 music/library/NS）。改 crumbs.json 這一處 → 品牌頁、專輯頁、曲目頁全部一起變。

作法
----
1. 走過 music/**/index.html，抓每頁 <div class="crumb"> 的分段文字（用 bs4 正規解析）。
2. 把「頁面目錄鏈」和 crumb 分段對齊（去掉 music 這層前綴 → 長度相同者視為精準對齊 = 投票）。
3. 每個目錄取眾數（多數決）→ 這變成該區塊的共用名稱。
4. 沒有精準對齊票數的目錄 → 用該目錄自己那一頁的 crumb 最後一段當 fallback。
5. 圖書館的目錄以 lib-index.json 的名稱為最終準（它本來就是全站結構來源）。

輸出：crumbs.json  { "music/library/NS": "Nash", ... }

用法
----
  python3 bin/build_crumbs.py            # 產生／更新 crumbs.json
  python3 bin/build_crumbs.py --report   # 只列統計與衝突，不寫檔
"""
import os, re, json, sys, html, collections

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRUMB = re.compile(r'<div class="crumb">(.*?)</div>', re.S)
A_TAG = re.compile(r'<a\b[^>]*>(.*?)</a>', re.S)


def plain(x):
    return html.unescape(re.sub(r'<[^>]+>', '', x)).strip()


def segs(crumb_html):
    """crumb 內文 → 分段文字 list（<a> 會整段取出，其餘用 / 或 > 切）。"""
    c = crumb_html.replace('<a <a=""', '<a')
    out = []
    parts = []
    pos = 0
    for m in A_TAG.finditer(c):
        parts.append(c[pos:m.start()])
        t = plain(m.group(1))
        if t:
            out.append(t)
        pos = m.end()
    parts.append(c[pos:])
    for p in parts:
        p = plain(p)
        for x in re.split(r'\s*>\s*|\s*/\s*', p):
            x = x.strip()
            if x:
                out.append(x)
    return out


def main():
    report = '--report' in sys.argv
    votes = collections.defaultdict(collections.Counter)
    selflab = {}
    pages = exact = 0
    for root, dirs, files in os.walk(os.path.join(BASE, 'music')):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules', 'assets')]
        if 'index.html' not in files:
            continue
        fp = os.path.join(root, 'index.html')
        rel = os.path.relpath(fp, BASE).replace(os.sep, '/')
        try:
            s = open(fp, encoding='utf-8', errors='ignore').read()
        except Exception:
            continue
        m = CRUMB.search(s)
        if not m:
            continue
        pages += 1
        L = segs(m.group(1))
        if not L:
            continue
        pdir = os.path.dirname(rel)
        chain = []
        cur = ''
        for part in pdir.split('/'):
            cur = cur + '/' + part if cur else part
            chain.append(cur)
        selflab[pdir] = L[-1]
        if len(chain) >= 1 and len(L) == len(chain) - 1:      # music 這層沒出現在 crumb
            for c, lab in zip(chain[1:], L):
                votes[c][lab] += 1
            exact += 1

    out = {}
    conflicts = {}
    for d, c in votes.items():
        top = c.most_common()
        out[d] = top[0][0]
        if len(top) > 1:
            conflicts[d] = top[:3]
    # 沒票的目錄 → 自己的頁面標籤
    for d, lab in selflab.items():
        if d not in out and d != 'music':
            out[d] = lab
    # 圖書館用 lib-index.json 的官方名稱覆蓋
    li = os.path.join(BASE, 'lib-index.json')
    if os.path.exists(li):
        for b in json.load(open(li, encoding='utf-8')):
            out['music/library/' + b['h']] = b['n']
            for a in b.get('albums', []):
                out['music/library/' + a['h']] = a['n']
                for t in a.get('t', []):
                    out['music/library/' + t['h']] = t['n']

    # 只留「有子頁」的區塊（＝真正共用：品牌／專輯／季／單元）→ 檔案小（1026 筆、約 52KB）
    withkids = set()
    for root, dirs, files in os.walk(os.path.join(BASE, 'music')):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules', 'assets')]
        if 'index.html' not in files:
            continue
        rel = os.path.relpath(root, BASE).replace(os.sep, '/')
        parts = rel.split('/')
        for i in range(1, len(parts)):
            withkids.add('/'.join(parts[:i]))
    out = {k: v for k, v in out.items() if k in withkids}
    out.setdefault('music', '圖書館音樂研究所')

    print('pages:', pages, 'exact:', exact, 'blocks:', len(out), 'conflicts:', len(conflicts))
    if report:
        for k, v in list(conflicts.items())[:20]:
            print('  CONFLICT', k, v)
        print('sample:', json.dumps({k: out[k] for k in list(out)[:5]}, ensure_ascii=False))
        return
    outp = os.path.join(BASE, 'crumbs.json')
    with open(outp, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    print('wrote', outp, os.path.getsize(outp), 'bytes')


if __name__ == '__main__':
    main()
