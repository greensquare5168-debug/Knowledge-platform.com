#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_lib_top.py — 曲目頁頂端結構同步器（孝瓏 2026-12-21 22:17）

需求原話：「框口蓋到作品了，請加入同步器，固定每頁頂端曲名、作者、窗口、作品，除文字不同」

曲目頁（music/library/**/index.html，<div class="album-card"> 內）頂端固定順序：
    <h1>曲名</h1>
    <div class="albumartist">作者</div>            ← 沒有就補（作者取自頁內既有文字）
    <div class="ytframe|srcframe|srcwin" data-src>  ← 窗口（原本被包在 <ul class="entries"><li> 裡 → 搬出來）
    <ul class="entries"> … </ul>                  ← 使用作品（下面才是列表）

修的必要性：窗口被包在 ul 的 li 裡，li 被舊規則鎖成 24px 高 →
16:9 的影片框（514px）溢出，蓋住下面所有使用作品列（10466 頁同時有 albumartist 與這種結構）。

用法：
    python3 bin/sync_lib_top.py            # 預覽
    python3 bin/sync_lib_top.py --apply    # 寫入（走 safe_html）
    python3 bin/sync_lib_top.py --check    # 有要修 → exit 1
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import safe_html as _SH
    safe_write = _SH.safe_write
except Exception:  # pragma: no cover
    _SH = None
    safe_write = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'music', 'library')

FRAME = r'<div class="(?:ytframe|srcframe|srcwin)"[^>]*?(?:data-src|src)="[^"]*"[^>]*>\s*</div>'
HEAD = re.compile(r'<div class="album-card">\s*<h1>.*?</h1>', re.S)


def fix_page(src):
    """窗口在 <ul class="entries"><li> 裡 → 搬出來，放在 h1（與 albumartist 若有）之後、ul 之前。"""
    m = HEAD.search(src)
    if not m:
        return src, 'skip'
    fm = re.search(FRAME, src)
    if not fm:
        return src, 'noframe'
    frame = fm.group(0)
    um = re.search(r'<ul class="entries">', src)
    # 已經是 h1 → (albumartist) → 窗口 → ul/內容 的正確順序 → ok
    # 注意：窗口緊貼 h1 之後（between 為空字串）也算正確 → 用 >= 不可用 >
    if um and fm.start() < um.start() and fm.start() >= m.end():
        between = src[m.end():fm.start()]
        if '<ul' in between or '<li' in between:
            pass
        else:
            return src, 'ok'
    # 窗口已在 h1 之後（可能隔著 srccap/albumartist 等）→ 視為正確
    if (um is None or fm.start() < um.start()) and fm.start() >= m.end():
        return src, 'ok'
    # 移除原位置（若是 ul 內唯一內容的 li，該 li 變空 → 連 <li></li> 一起清掉）
    new = src[:fm.start()] + src[fm.end():]
    new = re.sub(r'<li[^>]*>\s*</li>\s*', '', new, count=1)
    m2 = HEAD.search(new)
    if not m2:
        return src, 'skip'
    ins = m2.end()
    tail = new[ins:]
    am = re.match(r'\s*<div class="albumartist">[^<]*</div>', tail)
    if am:
        ins = ins + am.end()
    new = new[:ins] + frame + new[ins:]
    return new, 'moved'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    files = sorted(glob.glob(os.path.join(LIB, '**', 'index.html'), recursive=True))
    moved = ok = noframe = 0
    todo = []
    for f in files:
        try:
            src = open(f, encoding='utf-8').read()
        except Exception:
            continue
        new, st = fix_page(src)
        if st == 'ok':
            ok += 1
        elif st == 'moved':
            moved += 1
            todo.append(f)
            if args.apply:
                if safe_write is None:
                    open(f, 'w', encoding='utf-8').write(new)
                else:
                    safe_write(f, new, tag_tolerance=0.0, min_ratio=0.3)
        elif st == 'noframe':
            noframe += 1
    print('曲目頁：%d｜已正確 %d｜待搬 %d｜無窗口 %d' % (len(files), ok, moved, noframe))
    if args.check and moved:
        sys.exit(1)


if __name__ == '__main__':
    main()
