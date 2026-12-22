#!/usr/bin/env python3
"""2026-12-22 孝瓏：「Kindred Spirit 與『翔翔＆可樂球＆樂樂姐姐』中間要空行，
                       小標與 Sleepy Monkey 中間不空行」

規則（掃全站）：
  · 小標列（<li …><div class="unit sm">…</div></li> 或 <li …><span class="role">…</span>…</li>）
  · 小標列「正上方」若沒有空行（直接接曲名列）→ 在它前面補一列 <li class="u4-pre-unit-blank">（看得見）
  · 小標列「正下方」一定要空行 → 有就保留（v525/v526 會壓成 0 → 不佔位）
用法: python3 bin/sync_unit_blanklines.py [--apply] [--check]
"""
import re, sys, glob, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from safe_html import safe_write

BLANK_VIS = '<li class="u4-pre-unit-blank" style="list-style:none;border:0;padding:0">&nbsp;</li>'
LI_SPLIT = re.compile(r'(<li\b[^>]*>.*?</li>)', re.S)

def is_unit(li):
    head = li.split('>')[0]
    if 'class="blankline"' in head: return None
    return '<div class="unit sm"' in li or '<span class="role">' in li

def fix_page(html):
    """回傳 (new_html, changed_bool)"""
    out = []
    changed = False
    # 2026-12-22 修：原本 for um in re.finditer(...) 邊改 html 邊用舊 offset → 產生 <ul class="e<li 破版（103 頁）
    #   → 先把所有 ul 區段列出、reversed 由後往前處理（前面的 offset 才不會被改動），用 start(1)/end(1) 回寫
    uls = list(re.finditer(r'<ul class="entries">(.*?)</ul>', html, re.S))
    for um in reversed(uls):
        inner = um.group(1)
        items = LI_SPLIT.findall(inner)
        if not items: continue
        parts = []
        last = 0
        for k, m in enumerate(LI_SPLIT.finditer(inner)):
            parts.append(inner[last:m.start()]); last = m.end()
            li = m.group(1)
            ht = li.split('>')[0]
            # remove stale marks
            if 'u4-pre-unit-blank' in ht and is_unit(li) is None:
                pass
            if k + 1 < len(items) and is_unit(items[k+1]):
                # this li is right ABOVE a unit row
                if is_unit(li) is None:
                    # it's a track row → need a visible blank
                    if 'class="blankline' in ht:
                        if 'u4-pre-unit-blank' not in ht:
                            # 空行改用獨立 class（不能留 blankline：v526c 會用 320-chain 壓成 0）
                            li = li.replace('class="blankline u4-pre-unit-blank"', 'class="u4-pre-unit-blank"')
                            if 'u4-pre-unit-blank' not in li:
                                li = li.replace('class="blankline', 'class="u4-pre-unit-blank', 1).replace('class="u4-pre-unit-blank"', 'class="u4-pre-unit-blank"',1)
                            changed = True
                    else:
                        parts.append(li)
                        parts.append(BLANK_VIS)
                        changed = True
                        continue
            # 小標列（div.unit.sm）正下方直接接曲目 → 該小標列加 u4-unit-tight（壓成 24px，不留底部空白）
            if '<div class="unit sm"' in li and 'wlname' not in li and k + 1 < len(items):   # 2026-12-22：小標＋曲目同一 li 不能再壓 24px（會重疊）
                nx = items[k+1]; nh = nx.split('>')[0]
                if not is_unit(nx) and 'blankline' not in nh and 'u4-pre-unit-blank' not in nh and 'u4-unit-tight' not in li.split('>')[0]:
                    li = li.replace('<li class="', '<li class="u4-unit-tight ', 1) if 'class="' in li.split('>')[0] else li.replace('<li', '<li class="u4-unit-tight"', 1)
                    changed = True
            li = li.replace('<li class="u4-unit-tight u4-after-unit"', '<li class="u4-after-unit u4-unit-tight"')
            li = li.replace('<li class="u4-unit-tight u4-before-unit"', '<li class="u4-before-unit u4-unit-tight"')
            parts.append(li)
        parts.append(inner[last:])
        new_inner = ''.join(parts)
        if new_inner != inner:
            html = html[:um.start(1)] + new_inner + html[um.end(1):]
    return html, changed

def main():
    apply = '--apply' in sys.argv
    check = '--check' in sys.argv
    root = pathlib.Path(__file__).resolve().parent.parent
    files = sorted(root.glob('music/**/index.html'))
    todo = 0
    for f in files:
        try: s = f.read_text(encoding='utf-8')
        except Exception: continue
        if 'unit sm' not in s and 'span class="role"' not in s: continue
        new, ch = fix_page(s)
        if ch:
            todo += 1
            if apply:
                safe_write(str(f), new, tag_tolerance=0.0, min_ratio=0.3)
    print(f"小標前空行同步：待修 {todo} 頁{'（已套用）' if apply else ''}")
    if check and todo: sys.exit(1)

if __name__ == '__main__':
    main()
