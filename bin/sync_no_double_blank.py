#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_no_double_blank.py — 空行「不重疊」同步器
（2026-12-29 孝瓏：「全站應該加個同步器，空行的地方只出現一次空行，
  不出現兩個或兩個以上空行重疊」）

為什麼會有重疊：
  代表「空行」的 HTML 寫法有好幾種，不同工具各自補自己的一種，補在同一位置就疊起來：
    ①  <div class="blankline">&nbsp;</div>
    ②  <li class="blankline" …>&nbsp;</li>
    ③  <li class="u4-pre-unit-blank" …>&nbsp;</li>    （小標正上方那一列）
    ④  <li class="u4-before-unit blankline" …>&nbsp;</li>（框前那一列）

規則（掃全站 δ 只刪不補）：
  1) 同一個位置連續出現 2 個以上的「空行標記」（中間只有容器標籤／空白／&nbsp;，
     沒有文字、曲名、小標）→ 只留第 1 個，其餘刪掉。
  2) **不補任何 class、不補空行** → 只刪重疊的那一列，其餘原封不動。
     （2026-12-29 修：原先會補 u4-pre-unit-blank 15 個 → 實測造成版面回歸，已拿掉）

用法：
  python3 bin/sync_no_double_blank.py            # dry-run：列出重疊位置
  python3 bin/sync_no_double_blank.py --apply    # 套用（safe_write 驗證）
  python3 bin/sync_no_double_blank.py --check    # 只數還剩幾處（0 = 乾淨）
"""
import re
import sys
import glob
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from safe_html import safe_write

ROOT = HERE.parent
SITE = ROOT / "music"

# 三種空行標記
MARK = re.compile(
    r'<div class="blankline">\s*&nbsp;\s*</div>'
    r'|<li\b[^>]*class="[^"]*(?:blankline|u4-pre-unit-blank)[^"]*"[^>]*>(?:\s*&nbsp;\s*)?</li>'
)

# 兩個空行之間「只有容器標籤」→ 同一位置
WRAPPER_ONLY = re.compile(r'\A(?:\s*</?(?:ul|li|div|span|p|section)\b[^>]*>)*\s*\Z')

# 空行後面緊接小標（用來決定要不要補 u4-pre-unit-blank）
NEXT_IS_UNIT = re.compile(
    r'\s*(?:(?:</?(?:ul|li|div)\b[^>]*>)\s*)*'
    r'(?:<div class="unit|<li[^>]*class="[^"]*r-(?:outro|intro)|<span class="role">)'
)


def find_pages():
    return sorted(glob.glob(str(SITE / "**" / "*.html"), recursive=True))


def collapse(text):
    """回傳 (new_text, removed, spots)。spots = [(offset, chain_len)]"""
    ms = list(MARK.finditer(text))
    if len(ms) < 2:
        return text, 0, []
    cuts = []          # 要刪掉的區間
    spots = []
    i = 0
    while i < len(ms):
        chain = [ms[i]]
        j = i + 1
        while j < len(ms) and WRAPPER_ONLY.match(text[chain[-1].end():ms[j].start()]):
            chain.append(ms[j])
            j += 1
        if len(chain) > 1:
            for b in chain[1:]:
                cuts.append((b.start(), b.end()))
            spots.append((chain[0].start(), len(chain)))
        i = j
    if not cuts:
        return text, 0, spots
    out = []
    pos = 0
    for cs, ce in cuts:
        out.append(text[pos:cs])
        pos = ce
    out.append(text[pos:])
    return "".join(out), len(cuts), spots


def add_pre_unit_class(text):
    """留下的空行若緊接小標、且不是 u4-before-unit → 補 u4-pre-unit-blank"""
    changed = 0
    out = []
    pos = 0
    for m in MARK.finditer(text):
        head = m.group(0)
        if 'u4-before-unit' in head or 'u4-pre-unit-blank' in head:
            continue
        if not NEXT_IS_UNIT.match(text, m.end()):
            continue
        # 在 class 裡補（div.blankline 就在 class 位置補；li.blankline 亦同）
        if 'class="blankline"' in head:
            new = head.replace('class="blankline"', 'class="blankline u4-pre-unit-blank"', 1)
        else:
            new = re.sub(r'class="([^"]*)"', lambda mm: 'class="%s u4-pre-unit-blank"' % mm.group(1), head, count=1)
        out.append(text[pos:m.start()])
        out.append(new)
        pos = m.end()
        changed += 1
    if not changed:
        return text, 0
    out.append(text[pos:])
    return "".join(out), changed


def main():
    apply = "--apply" in sys.argv
    check = "--check" in sys.argv
    total = 0
    pages = 0
    fixed_cls = 0
    detail = []
    for f in find_pages():
        try:
            s = open(f, encoding="utf-8").read()
        except Exception:
            continue
        if "blankline" not in s and "u4-pre-unit-blank" not in s:
            continue
        new, n, spots = collapse(s)
        # 2026-12-29：不自動補 u4-pre-unit-blank（那會讓 div.blankline+unit 變成 24px，版面回歸）
        #   → 只刪重疊的空行，class 不動。補空行由 sync_unit_blanklines.py 負責。
        if n:
            total += n
            pages += 1
            detail.append((f, n))
            if apply:
                safe_write(f, new, tag_tolerance=0.9)  # 刻意刪掉重疊的空行 li → 容許少量標籤減少
    rel = lambda p: str(pathlib.Path(p).relative_to(ROOT))
    if check:
        print(f"重疊空行：{total} 處 / {pages} 頁")
        return 0 if total == 0 else 1
    print(f"{'套用' if apply else 'dry-run'}：重疊空行 {total} 處 / {pages} 頁"
          + (f"（另補 u4-pre-unit-blank {fixed_cls} 個）" if fixed_cls else ""))
    for f, n in detail[:30]:
        print(f"  {rel(f)}  x{n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
