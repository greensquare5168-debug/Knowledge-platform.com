#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_fun_easy_classes.py — YOYO FUN輕鬆／黑蕉FUN輕鬆 小標／大標分級＋去掉「回來」列
（孝瓏 2026-12-27 19:44：「加入同步器『廣告後片段』要小標，由來和啦啦隊也要小標，『小籠包VS漢堡包』大標，
   回來 Little Monsters … 不要了」）

規則（只動這兩個節目）：
  1. 小標（.unit.sm）：data-label 或文字結尾是「由來／啦啦隊」，或＝「廣告後片段」
     → class="unit sm"
  2. 大標（.unit）：開場單元名（小籠包VS漢堡包／小籠包與漢堡包、黑蕉急急問、黑蕉記者會、
     黑蕉偵探社…、YOYO FUN一下…、黑蕉FUN一下 等）→ 保持 class="unit"
     （2026-12-27 20:10 孝瓏：「YOYO FUN輕鬆『片尾曲』標題要小標」→ 片尾曲（及片頭曲）改小標）
  3. 「回來」列（<li><span class="role">回來</span>…</li>）＋它前面那列空行標記 → 整列刪掉
     （連同 <li class="u4-pre-unit-blank"…> 佔位），不影響其他列
用法：python3 bin/sync_fun_easy_classes.py [--apply] [--check]
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from safe_html import safe_write

SHOWS = ['music/company/YOYOTV/YOYO-Fun-Easy', 'music/company/YOYOTV/Black-Banana-Fun-Easy']
UNIT_OPEN = re.compile(r'<div class="(unit(?: sm)?)"([^>]*)>')
SM_SUFFIX = ('由來', '啦啦隊')
SM_EXACT = ('廣告後片段', '片尾曲', '片頭曲')
# 2026-12-27 20:48 孝瓏：「『黑蕉急急問』請改成小標，School Days 曲目頁要標記『小籠包與漢堡包 黑蕉急急問』」
#   → 黑蕉急急問 是 .unit sm 小標（頁面上也改小標）
SM_INFIX = ('黑蕉急急問',)
DROP_ROLES = ('回來',)


def pages():
    for sh in SHOWS:
        d = os.path.join(SITE, sh)
        for name in sorted(os.listdir(d)):
            if name == 'index.html':
                continue
            p = os.path.join(d, name, 'index.html')
            if os.path.isfile(p):
                yield p


# 2026-12-27 21:30 孝瓏（黑蕉FUN輕鬆 EP09）：「『法式薄餅』和『潤餅』請改成小標，
#   『法式薄餅』上方加入『小籠包與漢堡包』大標」
#   → 食物的「口味名」本身（法式薄餅／潤餅…）也要是 .unit sm 小標
#     （一般只有「…的由來／…啦啦隊」才是小標，這兩個是 XXvsYY 集的兩道菜名）
#   → 用「該集標題 h1 的 XXvsYY」對應的兩個名稱來判定，避免全站亂掃
SM_H1_SPLIT = True


def _h1_aliases(html):
    m = re.search(r'<h1>([^<]*)</h1>', html)
    if not m:
        return set()
    t = m.group(1)
    t = re.sub(r'^.*第\d+集\s*', '', t).strip()
    parts = re.split(r'\s*vs\s*', t)
    return {p.strip() for p in parts if p.strip()}


def should_sm(label, aliases=()):
    return (label in SM_EXACT or label.endswith(SM_SUFFIX) or label.startswith(SM_INFIX)
            or label in aliases)


def fix_units(html):
    n = 0
    aliases = _h1_aliases(html) if SM_H1_SPLIT else set()
    def repl(m):
        nonlocal n
        cls, attrs = m.group(1), m.group(2)
        lm = re.search(r'data-label="([^"]*)"', attrs)
        if not lm:
            return m.group(0)
        want = 'unit sm' if should_sm(lm.group(1), aliases) else 'unit'
        # 2026-12-27 20:46 孝瓏：「今天你想吃什麼」→ 小標（FUN輕鬆 EP02 新增加的小標，不是大標）
        if lm.group(1).startswith('今天你想吃什麼'):
            want = 'unit sm'
        if cls != want:
            n += 1
            return f'<div class="{want}"{attrs}>'
        return m.group(0)
    return UNIT_OPEN.sub(repl, html), n


def drop_role_rows(html):
    """刪掉 <li> 內含 <span class="role">回來</span> 的整列（含其前面的佔位空行 li）"""
    n = 0
    out = html
    for role in DROP_ROLES:
        pat = re.compile(r'<li[^>]*>(?:(?!</li>).)*?<span class="role">' + re.escape(role) +
                         r'</span>.*?</li>', re.S)
        while True:
            m = pat.search(out)
            if not m:
                break
            start = m.start()
            # 前面緊鄰的佔位空行 li（u4-pre-unit-blank / blankline）也一起刪
            pre = re.compile(r'<li class="(?:u4-pre-unit-blank|u4-before-unit[^"]*|blankline)"[^>]*>[^<]*</li>\s*$')
            head = out[:start]
            pm = pre.search(head)
            if pm:
                start = pm.start()
            out = out[:start] + out[m.end():]
            n += 1
    return out, n


def main():
    apply = '--apply' in sys.argv
    check = '--check' in sys.argv
    fch = uch = dch = 0
    for p in pages():
        h = open(p, encoding='utf-8').read()
        new, un = fix_units(h)
        new, dn = drop_role_rows(new)
        if un or dn:
            fch += 1; uch += un; dch += dn
            if apply:
                safe_write(p, new, tag_tolerance=0.0, min_ratio=0.3)
            elif check:
                print('  ', os.path.relpath(p, SITE), f'unit={un} drop={dn}')
    print(f'小標/大標＋刪「回來」：{"已套用" if apply else "待改"} {uch} 個 unit、{dch} 列「回來」/ {fch} 頁')
    if check and fch:
        sys.exit(1)


if __name__ == '__main__':
    main()
