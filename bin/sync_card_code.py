#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""卡片編號位置同步器（孝瓏 2027-01-02 09:58：「編號寫在專輯名下面，不要寫在角落」）

做什麼
------
`.albumlist.cards` 的每張卡：
  封面裡的 <span class="codechip">CODE</span>（角落小標）→ 搬到 cbody 裡 <span class="rn"> 之後
  變成 <span class="cardcode">CODE</span>（專輯名下面、徽章勾叉那行上面）。
  （封面留白、字級由 style.css 的 .albumlist.cards 規則控制）

用法：
  python3 bin/sync_card_code.py            # 預覽
  python3 bin/sync_card_code.py --apply    # 寫入
  python3 bin/sync_card_code.py --check    # 有待改 → exit 1
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:  # noqa: BLE001
    safe_write = None

ROOT = '/home/jasonlin/clawd/projects/罐頭音樂/網站demo2'
LI_RE = re.compile(r'<li><a class="row".*?</a></li>', re.S)
CHIP_RE = re.compile(r'<span class="codechip">([^<]*)</span>')


def rn_end(frag, start):
    """從 <span class="rn"> 開始，回傳對應 </span> 之後的位置"""
    i = start
    depth = 0
    for m in re.finditer(r'<span\b[^>]*>|</span>', frag[start:]):
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        else:
            depth += 1
        i = start + m.end()
    return -1


def fix_frag(frag):
    m = CHIP_RE.search(frag)
    if not m:
        return frag
    code = m.group(1).strip()
    new = frag[:m.start()] + frag[m.end():]
    tag = '<span class="cardcode">%s</span>' % code
    if 'class="cfoot"' in new:
        pos = new.index('<span class="cfoot"')
        return new[:pos] + tag + new[pos:]
    rn = new.find('<span class="rn">')
    if rn >= 0:
        e = rn_end(new, rn)
        if e > 0:
            return new[:e] + tag + new[e:]
    return frag


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    pages = changed_pages = changed_cards = 0
    for p in sorted(glob.glob(os.path.join(ROOT, '**/index.html'), recursive=True)):
        if '/.aside-backup/' in p:
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        if 'albumlist cards' not in s or 'codechip' not in s:
            continue
        pages += 1
        cnt = [0]

        def rep(m):
            f = m.group(0)
            nf = fix_frag(f)
            if nf != f:
                cnt[0] += 1
            return nf

        ns = LI_RE.sub(rep, s)
        if cnt[0]:
            changed_pages += 1
            changed_cards += cnt[0]
            if a.apply:
                safe_write(p, ns) if safe_write else open(p, 'w', encoding='utf-8').write(ns)
            elif changed_pages <= 3:
                print('  ' + os.path.relpath(p, ROOT))
    print('卡片頁 %d｜需改 %d 頁 %d 張' % (pages, changed_pages, changed_cards))
    if a.check and changed_pages:
        sys.exit(1)


if __name__ == '__main__':
    main()
