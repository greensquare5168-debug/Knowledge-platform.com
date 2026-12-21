#!/usr/bin/env python3
"""2026-12-21 孝瓏：「標題」上下的空行要用真的空行（li.blankline），不是 CSS 拉間距。
在每個 <li …><span class="role">…</span>… 曲目列：
  - 前面若是同一個 ul.entries 的曲目列、且不是 blankline / unit → 插入 <li class="blankline">…</li>
  - 後面若是同一個 ul.entries 的曲目列、且不是 blankline / unit → 插入 <li class="blankline">…</li>
用法: python3 bin/insert_role_blanklines.py [--apply] [目錄]
"""
import re, sys, pathlib

BLANK = '<li class="blankline" style="list-style:none;border:0;padding:0">&nbsp;</li>'
LI_RE = re.compile(r'<li\b[^>]*>.*?</li>', re.S)

def fix(html: str):
    changed = 0
    out, pos = [], 0
    # 只在 <ul class="entries">…</ul> 內處理
    for um in re.finditer(r'<ul class="entries">(.*?)</ul>', html, re.S):
        inner = um.group(1)
        items = list(LI_RE.finditer(inner))
        if not items:
            continue
        parts, last = [], 0
        for k, m in enumerate(items):
            parts.append(inner[last:m.start()])
            li = m.group(0)
            last = m.end()
            if 'class="blankline"' in li.split('>')[0]:
                parts.append(li); continue
            if '<span class="role">' not in li:
                parts.append(li); continue
            # 前面補空行
            if k > 0:
                prev = items[k-1].group(0).split('>')[0]
                if 'class="blankline"' not in prev and 'class="unit' not in prev:
                    parts.append(BLANK); changed += 1
            parts.append(li)
            # 後面補空行
            if k + 1 < len(items):
                nxt = items[k+1].group(0).split('>')[0]
                if 'class="blankline"' not in nxt and 'class="unit' not in nxt:
                    parts.append(BLANK); changed += 1
        parts.append(inner[last:])
        new_inner = ''.join(parts)
        if new_inner != inner:
            out.append(html[pos:um.start(1)]); out.append(new_inner); pos = um.end(1)
    out.append(html[pos:])
    return ''.join(out), changed

def main():
    apply = '--apply' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    root = pathlib.Path(args[0] if args else 'music')
    files = sorted(root.rglob('index.html'))
    tot_files = tot_ins = 0
    for f in files:
        s = f.read_text(encoding='utf-8')
        if '<span class="role">' not in s:
            continue
        new, n = fix(s)
        if n:
            tot_files += 1; tot_ins += n
            if apply:
                f.write_text(new, encoding='utf-8')
    print(f"{'APPLIED' if apply else 'DRY-RUN'}: {tot_files} files, {tot_ins} blanklines inserted (of {len(files)} pages)")

if __name__ == '__main__':
    main()
