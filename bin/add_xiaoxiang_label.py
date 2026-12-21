#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""低年級版 CD（Knowledge-Reading-Book）曲目區塊開頭加小標「翔翔＆可樂球＆樂樂姐姐」
（孝瓏 2026-12-21 14:40：每個曲目空行的地方也要加，例：寵物大集合的 Peg the Piper、Marching Tots、Easy Peasy、Jolly Jack；
  「奇酷網快報」段落不需加）
規則：
  A. 每個 class="blankline" 曲目空行（不含 u4-before-unit 段落空行）之後 → 加小標
  B. 每個大單元標題（div.unit 非 sm）後的第一列 → 加小標（section 開頭，如 Easy Peasy）
  C. 跳過：奇酷網快報 段落；小單元（sm）；已有小標者不重複
用法：python3 bin/add_xiaoxiang_label.py [--apply] [dir]
"""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from safe_html import safe_write

LABEL = '翔翔＆可樂球＆樂樂姐姐'
INSERT = '<li class="u4-after-unit"><div class="unit sm" data-label="%s">%s</div></li>' % (LABEL, LABEL)
BLANK_RE = re.compile(r'<li class="blankline" style="list-style:none;border:0;padding:0">&nbsp;</li>')
UNIT_RE = re.compile(r'<div class="unit[^"]*" data-label="([^"]*)"')
SEC_RE = re.compile(r'<div class="unit(?![^>]*\bsm\b)[^>]*data-label="([^"]*)"[^>]*>.*?</div>\s*(<ul class="entries">)(.{0,220})')
SKIP_SEC = ('智慧天地', '知識寶庫', '知識包', '時事補給站', '小試身手', '一唱', '語文養成館',
            '數學益智館', '聰明小廚師', '金頭腦', '片尾曲')

def fix(s):
    n = 0
    out = []; pos = 0
    for m in BLANK_RE.finditer(s):
        if m.start() < pos: continue
        units = [u.group(1) for u in UNIT_RE.finditer(s, 0, m.start())]
        sec = units[-1] if units else ''
        if '奇酷網快報' in sec: continue
        if LABEL in s[m.end():m.end()+220]: continue
        out.append(s[pos:m.end()]); out.append(INSERT); pos = m.end(); n += 1
    out.append(s[pos:]); s = ''.join(out)

    out = []; pos = 0
    for m in SEC_RE.finditer(s):
        name = m.group(1)
        if '奇酷網快報' in name or any(k in name for k in SKIP_SEC): continue
        if LABEL in m.group(3): continue
        ins_at = m.start(2) + len(m.group(2))
        if ins_at < pos: continue
        out.append(s[pos:ins_at]); out.append(INSERT); pos = ins_at; n += 1
    out.append(s[pos:]); s = ''.join(out)
    return s, n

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
