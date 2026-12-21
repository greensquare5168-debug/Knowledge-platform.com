#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_srccap_top.py — 「來源網站 + 前往網站」一律放在視窗上方（2026-12-21 10:05 孝瓏）

需求原話：「加入同步器前往網站按鈕一律在窗口上方」

規則（逐字搬原文，不改內容）：
  1. 找 `<div class="srccap">來源網站：…前往網站…</div>`
  2. 目標位置 = 視窗 `<div class="srcframe">` 的正上方（緊鄰，中間只留換行）
  3. 原位置可能被包在 `<li>` / `<p>` / 單獨 div（曲目頁 ul 之後、作品頁列內）→ 搬走
     搬走後留下來的「空殼」<li …>…</li>（裡面只剩空白）→ 併同刪掉
  4. 已經在視窗正上方 → ok，不動

不動：iframe 視窗、data-src、其他元素、來源文字＋winlink 逐字

用法：
  python3 bin/sync_srccap_top.py --check
  python3 bin/sync_srccap_top.py --apply
  python3 bin/sync_srccap_top.py --show YOYO-Fun-Easy   # 只看/只修路徑含此字樣
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
try:
    from safe_html import safe_write
except Exception:  # pragma: no cover
    safe_write = None

LIB = 'music'
CAP_RE = re.compile(r'<div class="srccap">\s*來源網站：[\s\S]*?</div>')
SRC_RE = re.compile(r'<div class="srcframe"[^>]*>.*?</div>', re.S)


def pick_cap(src):
    for m in CAP_RE.finditer(src):
        if '前往網站' in m.group(0):
            return m
    return None


def drop_empty_shell(text, at):
    """at 是剛被挖掉的 srccap 的位置；若包住它的 li/p 現在只剩空白 → 連殼一起刪。"""
    # 往前找最近的未閉合 <li ...> 或 <p ...>
    best = None
    for tag in ('li', 'p'):
        i = text.rfind('<%s' % tag, 0, at)
        if i == -1:
            continue
        if text.rfind('</%s>' % tag, 0, at) > i:
            continue  # 已經閉合 → 不在殼裡
        gt = text.find('>', i)
        if gt == -1:
            continue
        if text[i:gt + 1].strip().startswith('<%s' % tag) and text[gt:at].strip() == '':
            best = (i, gt + 1)
    if not best:
        return text, False
    i, gt = best
    mclose = re.match(r'\s*</(?:li|p)>', text[at:])
    if not mclose:
        return text, False
    return text[:i] + text[at + mclose.end():], True


def fix_page(src):
    """回傳 (new_src, status)；status: ok / moved / nolink / nosrc"""
    m = pick_cap(src)
    if not m:
        return src, 'nolink'
    sm = SRC_RE.search(src)
    if not sm:
        return src, 'nosrc'
    # 已在視窗正上方（中間只有空白）
    if sm.start() >= m.end() and not src[m.end():sm.start()].strip():
        return src, 'ok'
    cap = m.group(0)
    new = src[:m.start()] + src[m.end():]
    new, _ = drop_empty_shell(new, m.start())
    sm2 = SRC_RE.search(new)
    if not sm2:
        return src, 'nosrc'
    ins = sm2.start()
    # 插入點：清掉多餘空行，讓 srccap 緊貼在視窗上面
    head = new[:ins].rstrip('\n')
    nl = '\n' if new[:ins].endswith('\n') else ''
    new = head + nl + cap + new[ins:]
    return new, 'moved'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--show', default='')
    a = ap.parse_args()
    stat = {}
    fixed = []
    for dp, ds, fs in os.walk(os.path.join(SITE, LIB)):
        if 'index.html' not in fs:
            continue
        if a.show and a.show not in dp:
            continue
        p = os.path.join(dp, 'index.html')
        if any(x in p for x in ('.aside-backup', '.editor-backups', '_admin')):
            continue
        src = open(p, encoding='utf-8', errors='ignore').read()
        if 'srccap' not in src:
            continue
        new, st = fix_page(src)
        stat[st] = stat.get(st, 0) + 1
        if st != 'moved':
            continue
        # 安全檢查：只允許「標籤變少」（空殼被刪），絕不允許任何標籤變多
        bad = []
        for tok in ('<li', '</li>', '<p', '</p>', '<ul', '</ul>', '<div', '</div>'):
            if new.count(tok) > src.count(tok):
                bad.append('%s 增加 %d→%d' % (tok, src.count(tok), new.count(tok)))
        if '前往網站' not in new or 'winlink' not in new:
            bad.append('前往網站/winlink 消失')
        if bad:
            stat['blocked'] = stat.get('blocked', 0) + 1
            print('  BLOCKED', os.path.relpath(p, SITE), ';'.join(bad))
            continue
        fixed.append(os.path.relpath(p, SITE))
        if a.apply:
            safe_write(p, new, tag_tolerance=0.0)
    print('統計:', stat, '將修:', len(fixed))
    for r in fixed[:10]:
        print('   ', r)
    if len(fixed) > 10:
        print('   …共', len(fixed))
    if a.check and fixed:
        sys.exit(1)


if __name__ == '__main__':
    main()
