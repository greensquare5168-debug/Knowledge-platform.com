#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""謎謎遊戲島 每集「標題 Cat & Mouse」→ 小標（孝瓏 2026-12-20 20:02 指示）

原樣：`<li><span class="role">標題</span><a …>Cat & Mouse - …</a>…</li>`（同一列）
改成：`<li class="r-intro"><div class="unit sm" data-label="標題">標題</div>` → 小標一行、Cat & Mouse 在下一行
＋ 之後補一個空行 li（「Cat & Mouse 與下面曲目要空行」）

範圍：Question-Game-Island 23 集（S21 12 集 ＋ 第22季 11 集）
幂等：已有 data-label="標題" → 跳過
用 safe_html.safe_write 寫入
"""
import os, re, sys, glob

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'bin'))
from safe_html import safe_write

DIR = os.path.join(BASE, 'music/company/YOYOTV/YOYO-Roll-Call/unit/Question-Game-Island')
SUB = '<div class="unit sm" data-label="標題">標題</div>'
BLANK = '<li class="blankline" style="list-style:none;border:0;padding:0">&nbsp;</li>'

# 標題 li（多行版）：<li>\n<span class="role">標題</span>\n<a …  …</li>
LI_RE = re.compile(r'<li[^>]*>\s*<span class="role">標題</span>\s*(<a )')


def fix(h):
    """回傳 (新內容, 改了幾個)"""
    n = 0
    out = []
    pos = 0
    for m in LI_RE.finditer(h):
        li_start = h.rfind('<li', 0, m.start(1))
        li_gt = h.find('>', li_start)
        li_open = h[li_start:li_gt + 1]
        # 已有 unit sm 標題小標（幂等）
        if SUB in h[li_start:m.end()]:
            continue
        rest = h[li_gt + 1:m.start(1)]
        new_inner = '\n' + SUB + '\n'
        out.append((li_start, m.start(1), li_open, new_inner))
        n += 1
    for li_start, a_start, li_open, new_inner in reversed(out):
        # 1) 該 li 內容改：標題小標 + <a …（保留原本格式）
        # 2) li open tag 加 class r-intro（若無）
        new_li = li_open
        if 'class="' in new_li:
            if 'r-intro' not in new_li:
                new_li = new_li.replace('class="', 'class="r-intro ', 1)
        else:
            new_li = new_li[:-1] + ' class="r-intro">'
        h = h[:li_start] + new_li + new_inner + h[a_start:]
        # 3) 在該 li 的 </li> 之後補空行（若還沒）
        li_end = h.find('</li>', h.find(SUB, li_start))
        if li_end == -1:
            continue
        after = li_end + len('</li>')
        tail = h[after:after + 200]
        if 'blankline' not in tail[:120]:
            h = h[:after] + '\n' + BLANK + h[after:]
    return h, n


def main():
    apply = '--apply' in sys.argv
    files = sorted(glob.glob(os.path.join(DIR, '**', 'index.html'), recursive=True))
    tot = 0
    for p in files:
        h = open(p, encoding='utf-8').read()
        if '標題' not in h:
            continue
        h2, n = fix(h)
        if n:
            print(os.path.relpath(p, DIR), n)
            tot += n
            if apply:
                safe_write(p, h2, tag_tolerance=0.95)
    print(f'共 {tot} 處｜{"已寫入" if apply else "DRY-RUN"}')


if __name__ == '__main__':
    main()
