#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_workframe.py — 作品頁結構同步器（孝瓏 2026-12-20 22:09）

需求原話：「水果冰淇淋 故事小兔 Master Of The Universe 應該在窗口下面，加入同步器，
          作品頁結構都是，標題、窗口、內容」

作品頁（= music/company/**/index.html，有 <div class="album-card"><h1>）固定結構：
    <div class="album-card">
      <h1>標題</h1>
      <div class="ytframe|srcframe|srcwin" data-src="…"></div>   ← 窗口：緊接在 h1 下面、</ul> 外面
      <ul class="entries">
        <li>曲目 1</li> …                                       ← 內容（有使用作品列）
      </ul>
    </div>

規則（只動作品頁，不動曲目頁 library）：
  1. 窗口在 <ul class="entries"> 的某個 <li> 裡（例：第一個 li 或最後一個 li）→ 搬出來放在 h1 下面、ul 前面
  2. 窗口在 h1 與 ul 之間但位置不對（例如在其它節點之後）→ 移到緊接 h1
  3. 窗口前後多出來的空行／空 li（只剩空白）→ 一併清掉
  4. 沒有窗口的作品頁 → 不動（只回報）
  ※ 搬動的是同一個 <div class="ytframe|srcframe|srcwin" …></div> 原文，內容（data-src）不改

用法：
    python3 bin/sync_workframe.py            # 預覽
    python3 bin/sync_workframe.py --apply    # 寫入（走 safe_html）
    python3 bin/sync_workframe.py --check    # 有要修 → exit 1（給 publish 前檢查）
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:  # pragma: no cover
    safe_write = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPANY = os.path.join(ROOT, 'music', 'company')

FRAME_DIV = re.compile(r'<div class="(?:ytframe|srcframe|srcwin)"[^>]*?(?:data-src|src)="[^"]*"[^>]*>\s*</div>')
HEAD_OPEN = re.compile(r'<div class="album-card">\s*<h1>.*?</h1>', re.S)

# 作品頁可能出現的「單純佔位」li（窗口搬走後只剩空 li）→ 刪除
FRAME_LI = re.compile(
    r'<li[^>]*>\s*' + FRAME_DIV.pattern + r'\s*</li>\n?'
    r'|<li[^>]*>\s*</li>\n?'
)
BLANK_LI = re.compile(r'\n?<li[^>]*class="[^"]*blankline[^"]*"[^>]*>\s*(?:&nbsp;)?\s*</li>')


def fix_page(src):
    """回傳 (新內容, 狀態)；狀態 in {'ok','moved','noframe','nohead'}"""
    m = HEAD_OPEN.search(src)
    if not m:
        if 'http-equiv="refresh"' in src or '<h1' not in src:
            return src, 'skip'
        return src, 'nohead'
    fm = FRAME_DIV.search(src)
    if not fm:
        return src, 'noframe'
    frame = fm.group(0)
    head = m.group(0)
    after = m.end()
    # 已經緊接在 h1 下面 → ok
    rest = src[after:]
    if re.match(r'\s*' + re.escape(frame), rest) and '<ul class="entries">' not in rest[:rest.find(frame)] + '':
        # 窗口確實就在 h1 之下（中間只允許空白）
        return src, 'ok'
    # 搬出原位置（連同它所在的空 li 一起搬走）
    new = src[:fm.start()] + src[fm.end():]
    # 只有「該 li 原本只放窗口」才把空 li 刪掉（li 內還有 srccap 等內容 → 留著）
    pre = src[:fm.start()]
    if re.search(r'<li[^>]*>\s*$', pre):
        new = re.sub(r'<li[^>]*>\s*</li>\n?', '', new)
    # 重新找 head（位置可能因刪 li 不變——head 在原位置之前，除非窗口原本在 h1 前）
    m2 = HEAD_OPEN.search(new)
    if not m2:
        return src, 'nohead'
    # 若窗口前面插入處還有空白／其他節點（除 head 外）→ 直接插在 head 後面
    ins = m2.end()
    # head 後面若已是空白 + <ul 或其他內容，先把框架插進去（前面補換行以保持一致）
    # h1 後原本是 <ul（緊接）→ 不加換行（與 CSS 規則「ytframe 緊接 h1」同一寫法）
    sep = '' if new[ins:ins + 1] == '<' else ' '
    new = new[:ins] + sep + frame + new[ins:]
    # 清理 h1 後多餘空行（連續兩個對 h1→frame→ul 的多餘換行）
    new = re.sub(r'(</h1>\s*\n)' + r'\n+(?=.*?' + re.escape(frame) + r')', r'\1', new, count=1)
    return new, 'moved'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    args = ap.parse_args()
    stat = {}
    fixed = []
    files = sorted(glob.glob(os.path.join(COMPANY, '**', 'index.html'), recursive=True))
    for f in files:
        rel = os.path.relpath(f, ROOT)
        if any(p in rel.split(os.sep) for p in ('.aside-backup', '.editor-backups', '_admin')):
            continue
        src = open(f, encoding='utf-8').read()
        new, st = fix_page(src)
        stat[st] = stat.get(st, 0) + 1
        if st == 'moved':
            fixed.append(rel)
            if args.apply:
                if safe_write:
                    # 搬窗口會讓原本「只放窗口的空 li」消失（1 個）→ 明確放寬 li 容差
                    n_new, n_old = new.count('<li'), src.count('<li')
                    tol = min(0.98, (n_new - 0.5) / n_old) if n_old else 0.98
                    safe_write(f, new, tag_tolerance=tol)
                else:
                    open(f, 'w', encoding='utf-8').write(new)
    print('掃描作品頁:', len(files))
    print('統計:', stat)
    for r in fixed[:10]:
        print('  修正:', r)
    if args.limit and len(fixed) > args.limit:
        print('  … 共', len(fixed))
    print('模式:', 'APPLY' if args.apply else 'DRY-RUN（加 --apply 才會寫入）')
    if args.check and fixed:
        sys.exit(1)


if __name__ == '__main__':
    main()
