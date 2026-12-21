#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""低年級版 CD（Knowledge-Reading-Book）只在「翔翔＆可樂球＆樂樂姐姐」片段前加小標。
孝瓏 2026-12-21 14:51 定義：
  ✔ 加：單曲獨立成段（1 首、沒有 Ⓢ標題 role、不在 奇酷網快報 段落內）→ 翔翔片段
        例：寵物大集合的 Peg the Piper、Marching Tots、Easy Peasy、Jolly Jack
  ✘ 不加：Ⓢ標題 那列（標題上方不加）、主故事段（多曲成段）、奇酷網快報 段、片尾曲
用法：python3 bin/add_xiaoxiang_label.py [--apply] [dir]
"""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from safe_html import safe_write

LABEL = '翔翔＆可樂球＆樂樂姐姐'
INSERT = '<li class="u4-after-unit"><div class="unit sm" data-label="%s">%s</div></li>' % (LABEL, LABEL)
TOK = re.compile(r'<li[^>]*>.*?</li>|<div class="unit[^"]*"[^>]*>.*?</div>', re.S)
UNIT = re.compile(r'<div class="unit([^"]*)" data-label="([^"]*)"')

def runs(s):
    out = []; cur = []; sec = ''
    for m in TOK.finditer(s):
        g = m.group(0)
        um = UNIT.match(g)
        if um:
            if 'sm' not in um.group(1).split():
                if cur: out.append((sec, cur)); cur = []
                sec = um.group(2)
            continue
        if 'blankline' in g[:170]:
            if cur: out.append((sec, cur)); cur = []
            continue
        cur.append((m.start(), g))
    if cur: out.append((sec, cur))
    return out

def fix(s):
    n = 0; ins = []
    for sec, items in runs(s):
        if len(items) != 1: continue
        g = items[0][1]
        if 'class="role"' in g[:200]: continue
        txt = re.sub(r'<[^>]+>', '', g)
        if '片尾曲' in txt[:20]: continue
        if '奇酷網快報' in sec: continue
        if LABEL in txt: continue
        ins.append(items[0][0])
    if not ins: return s, 0
    out = []; last = 0
    for p in ins:
        out.append(s[last:p]); out.append(INSERT); last = p; n += 1
    out.append(s[last:])
    return ''.join(out), n

def main():
    apply = '--apply' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    root = pathlib.Path(args[0] if args else 'music/company/Benesse/Lower-Grade/Knowledge-Reading-Book')
    tf = ti = 0
    for f in sorted(root.glob('*/index.html')):
        s = f.read_text(encoding='utf-8')
        new, n = fix(s)
        if n:
            tf += 1; ti += n
            if apply:
                safe_write(str(f), new, min_ratio=0.5, tag_tolerance=0.5)
    print(('APPLIED' if apply else 'DRY-RUN'), tf, 'files', ti, 'labels')

if __name__ == '__main__':
    main()
