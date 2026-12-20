#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YOYO童話世界 全 30 集（孝瓏 2026-12-20 19:59 指示）

1) 「故事片段」第一首曲目的上方加「故事」小標（同款 unit sm）
   - 判定（網站編輯規則 §35-37、§77-82）：哥哥姐姐框 → 遇空行 → 空行之後的曲目＝故事片段
     （框後第一首若與框之間有空行 → 故事片段；沒有空行 → 哥哥姐姐片段）
   - 插入位置：故事片段第一列 <li> 的第一個子節點（與「材料」「標題」同款：標題在上、曲名在下）
       <li ...><div class="unit sm" data-label="故事">故事</div><a ...>曲名</a>…
     例：EP01 兔子公主段的 Pianola Waltz、雷力的運動鞋段的 My Bonny Lies Over The Ocean 上方
   -「哥哥姐姐」小標、故事名大框完全不動
   - 曲目頁段落 parser（sync_tonghua_labels）要同步把「故事」加進 SKIP_LABELS
2) 兩個相鄰的空行 → 只留一個（「一個地方只要空一次行」）
   - 相鄰 = 中間只有 HTML 空白／換行／註解（含 </ul> 之後緊接的下一個空行）
     * <li class="u4-before-unit blankline">…</li></ul><li class="u4-before-unit blankline">…</li>
       → 刪 </ul> 之後那個（保留 ul 內的空行：sync_track_layout 與 style.css 靠它判定「已補」）
     * <div class="blankline">…</div></ul><div class="blankline">…</div>
     * ul.entries 內相鄰空行、div.blankline 相鄰空行
3) 只動 YOYO-World-of-Fairy-Tale/EP*/index.html（30 集）；節目首頁 index.html 不動
幂等：已有「故事」小標 or 已無相鄰空行 → 跳過
"""
import os, re, sys, glob

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'bin'))
from safe_html import safe_write

DIR = os.path.join(BASE, 'music/company/YOYOTV/YOYO-World-of-Fairy-Tale')
STORY_SUB = '<div class="unit sm" data-label="故事">故事</div>'

BL_LI = r'<li[^>]*class="[^"]*blankline[^"]*"[^>]*>(?:(?!</li>).)*?</li>'
BL_DIV = r'<div class="blankline">[^<]*</div>'
BL = r'(?:' + BL_LI + r'|' + BL_DIV + r')'
# 相鄰空行：前一個空行 → (空白/換行/註解) → 可選 </ul> → (空白) → 下一個空行
ADJ = re.compile(r'(' + BL + r')((?:\s|<!--.*?-->)*)(?:(</ul>)(\s*))?(' + BL + r')', re.S)
# 空 ul（只有一個空行）→ 接 div.blankline：合併成單一空行（ EP12 特有）
EMPTY_UL = re.compile(r'<ul[^>]*>\s*' + BL + r'\s*</ul>\s*(' + BL_DIV + r')')


def dedupe_blanks(h):
    """相鄰（重疊）空行 → 只留一個。回傳 (新內容, 刪了幾個)"""
    n = 0
    while True:
        m = EMPTY_UL.search(h)
        if m:
            h = h[:m.start()] + m.group(1) + h[m.end():]
            n += 1
            continue
        m = ADJ.search(h)
        if not m:
            break
        # 保留前一個；若前一個在 </ul> 之前、後一個在 </ul> 之後 → 刪後一個（保留 </ul>）
        tail = ('</ul>' + m.group(4)) if m.group(3) else ''
        h = h[:m.start()] + m.group(1) + tail + h[m.end():]
        n += 1
    return h, n


def add_story_sub(h):
    """故事片段第一列前面加「故事」小標。回傳 (新內容, 加了幾個)"""
    n = 0
    # 掃描所有「空行之後緊接曲目列」
    # 第一列 <li> 的 <a> 有時沒有 class="wlname"（舊列）→ 一律以「空行後第一個 <li>」判定
    pat = re.compile(BL + r'(?:\s*(?:</ul>)\s*|\s*)(?:<ul[^>]*>\s*)?(<li(?![^>]*blankline)[^>]*>\s*)(<a\s)')

    out = []
    for m in pat.finditer(h):
        li_open = m.group(1)
        # 這列前面是否有「哥哥姐姐」框（＝故事片段）而不是片頭曲／片尾曲
        pre = h[:m.start()]
        units = list(re.finditer(r'<div class="unit[^"]*" data-label="([^"]+)"', pre))
        # 找最近一個「不是故事小標」的 unit（故事小標本身不能當依據）
        lab = None
        for u in reversed(units):
            if u.group(1) != '故事':
                lab = u.group(1)
                break
        if lab is None:
            continue
        if lab in ('片頭曲', '片尾曲', '廣告後片段'):
            continue
        # 已有小標？
        if STORY_SUB in h[m.end(1) - len(li_open):m.start(2)] or STORY_SUB in li_open:
            continue
        out.append((m.start(1), m.end(1)))
        n += 1
    # 由後往前插
    for s, e in reversed(out):
        h = h[:e] + STORY_SUB + h[e:]
    return h, n


def main():
    apply = '--apply' in sys.argv
    files = sorted(glob.glob(os.path.join(DIR, 'EP*', 'index.html')))
    tot_b = tot_s = 0
    for p in files:
        h = open(p, encoding='utf-8').read()
        h1, nb = dedupe_blanks(h)
        h2, ns = add_story_sub(h1)
        tot_b += nb
        tot_s += ns
        ep = p.split('/')[-2]
        if nb or ns:
            print(f'{ep}: 空行合併 {nb}｜故事小標 {ns}')
            if apply:
                # 這 30 集本來就有重疊空行，每集刪 1～5 個 <li>／</li>（例：46→41）→ 另設容差由 0.98 下調
                safe_write(p, h2, tag_tolerance=0.80)
    print(f'共 {len(files)} 集｜空行合併 {tot_b}｜故事小標 {tot_s}｜{"已寫入" if apply else "DRY-RUN"}')


if __name__ == '__main__':
    main()
