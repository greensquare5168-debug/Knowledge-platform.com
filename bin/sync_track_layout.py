#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_track_layout.py — 曲目頁結構同步器（孝瓏 2026-12-12 15:41）

需求原話：「曲目頁每頁的結構，都是頂端曲名、下面作者，然後yt或網站窗口，然後是使用作品」

統一結構（曲目頁 = 有 <h1> + <div class="albumartist"> 的頁面）：
    <h1>曲名</h1>
    <div class="albumartist">作者</div>
    <ul class="entries">
      <li><div class="ytframe|srcframe|srcwin">…</div></li>   ← 窗口永遠是「第一個 li」
      <li>使用作品 1</li>
      <li>使用作品 2</li>
      …                                                        ← 已按網站排法排序，不動
    </ul>

修正範圍（只動結構，不動內容／不動順序）：
  1. 窗口裸在 <ul class="entries"> 直屬層（不在 <li> 內）→ 包進 <li>，並搬到清單最前面
  2. 窗口在後面某個 li 裡（不是第一個 li）→ 把那個 li 搬到第一個
  3. 窗口重複（多個）→ 只保留第一個，其餘移除並回報
  4. 沒有窗口但有 h1+albumartist 的曲目頁 → 只回報（不補空框）
  5. 【2026-12-12 23:1x 孝瓏定案】作品頁的「框」如果正上方是一般文字（曲目列）而不是空行
     → 在框與文字之間補一行「實空行」（真的佔一行高、選取會反白）：
       <li class="blankline" style="list-style:none;border:0;padding:0">&nbsp;</li>
     判定：框（div.unit / div.unit.sm，不在 .adsec 內）往上找前一個「有渲染高度的兄弟節點」，
     若它是 <ul class="entries"> 或含曲目的 <li>（＝一般文字行）→ 就是缺空行。
     若上方已經是 .blankline 或 .adsec 或根本是第一個節點 → 不動。

用法：
    python3 bin/sync_track_layout.py            # 預覽（只列差異統計＋前 10 例）
    python3 bin/sync_track_layout.py --apply    # 寫入
    python3 bin/sync_track_layout.py --apply --limit 50
"""
import argparse
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SITE = os.path.join(ROOT, 'music')

FRAME_CLS = ('ytframe', 'srcframe', 'srcwin')
FRAME_RE = re.compile(r'<div class="(?:ytframe|srcframe|srcwin)"')


def write_safe(path, text):
    """走 safe_html 安全寫檔；失敗則直接寫。"""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
        from safe_html import safe_write
        safe_write(path, text)
        return 'safe'
    except Exception:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)
        return 'plain'


def split_li(body):
    """把 <ul> 內文切成 top-level 區塊（li / 裸 div.ytframe / 其他）"""
    chunks = []
    i = 0
    n = len(body)
    token_re = re.compile(r'<li>|</li>|<div class="(?:ytframe|srcframe|srcwin)"')
    while i < n:
        m = token_re.search(body, i)
        if not m:
            if body[i:].strip():
                chunks.append({'type': 'other', 'html': body[i:]})
            break
        if m.start() > i:
            pre = body[i:m.start()]
            if pre.strip():
                chunks.append({'type': 'other', 'html': pre})
        tok = m.group(0)
        if tok == '<li>':
            end = body.find('</li>', m.end())
            if end < 0:
                chunks.append({'type': 'other', 'html': body[m.start():]})
                break
            chunks.append({'type': 'li', 'html': body[m.start():end + 5]})
            i = end + 5
        else:
            # 裸 div frame（可能內含 iframe / div 嵌套）→ 用 div 深度配對
            j = m.end()
            depth = 1
            while depth > 0:
                nxt = re.search(r'<div\b|</div>', body[j:])
                if not nxt:
                    j = len(body)
                    break
                j += nxt.end()
                if nxt.group(0) == '</div>':
                    depth -= 1
                else:
                    depth += 1
            chunks.append({'type': 'frame', 'html': body[m.start():j]})
            i = j
    return chunks


def has_frame(html):
    return bool(FRAME_RE.search(html))


def process(path, apply):
    src = open(path, encoding='utf-8').read()
    if '<div class="albumartist">' not in src:
        return None
    m = re.search(r'(<ul class="entries">)(.*?)(</ul>)', src, re.S)
    if not m:
        return None
    head, body, tail = m.group(1), m.group(2), m.group(3)
    if not has_frame(body):
        return {'path': path, 'status': 'no-frame'} if '<h1>' in src else None

    chunks = split_li(body)
    frames = []
    others = []
    for c in chunks:
        if has_frame(c['html']):
            frames.append(c)
        else:
            others.append(c)

    if not frames:
        return None

    # 視窗 token 取「第一個 frame 區塊」的內容（若裸 frame 直接包 li，若 li 已含 frame 則原樣用）
    first = frames[0]
    if first['type'] == 'li':
        frame_html = first['html']
    else:
        frame_html = '<li>' + first['html'].strip() + '</li>'
    dropped = len(frames) - 1

    new_chunks = [{'type': 'li-frame', 'html': frame_html}] + others
    already = (len(frames) == 1 and first['type'] == 'li' and chunks and chunks[0] is first
               and all(c['type'] != 'frame' for c in others))
    if already:
        return {'path': path, 'status': 'ok'}

    new_body = '\n'.join(c['html'].strip() for c in new_chunks if c['html'].strip())
    new_src = src[:m.start()] + head + new_body + tail + src[m.end():]
    layout_fixed = new_src != src
    if apply and layout_fixed:
        write_safe(path, new_src)
    return {'path': path, 'status': 'fixed' if layout_fixed else 'ok',
            'dropped': dropped, 'blanks': 0}


def fill_blank_lines(path, apply):
    """⑤ 框上方是一般文字行 → 補一行實空行（預設佔位、選取會反白）。
    回傳 None（不需處理）或 {'path','status','blanks'}。"""
    src = open(path, encoding='utf-8').read()
    if '<div class="unit' not in src or '</main>' not in src:
        return None
    new_src, blanks = add_blank_before_units(src)
    if not blanks:
        return None
    if apply:
        write_safe(path, new_src)
    return {'path': path, 'status': 'blank-filled', 'blanks': blanks}


# ===== 統一空行 token（與 add_usage_entry / reorder_by_record 同一種，真的佔位、選取會反白）=====
BLANK_LI = '<li class="blankline" style="list-style:none;border:0;padding:0">&nbsp;</li>'
BLANK_DIV = '<div class="blankline">&nbsp;</div>'
UNIT_OPEN_RE = re.compile(r'<div class="unit(?: sm| ad)?"')

# 需要在框前補空行的「框 token 掃描」（頁級，跨 ul / adsec / blankline）
PAGE_TOK_RE = re.compile(
    r'<ul\b[^>]*class="entries"[^>]*>.*?</ul>'      # 曲目清單（整段）
    r'|<div class="unit(?: sm| ad)?"[^>]*>.*?</div>'  # 框
    r'|<div class="blankline"[^>]*>.*?</div>'         # 空行
    r'|<div class="adsec[^" ]*"'                      # adsec 開頭（代表段落框）
    r'|<div class="adsec[^" ]*"[^>]*>.*?</div>',
    re.S)


def add_blank_before_units(src):
    """在「正上方是一般文字行」的框前面補一行實空行。回傳 (新內容, 補了幾處)。"""
    out = []
    last = 0
    prev = None          # 前一個有意義的 token 原文
    fixed = 0
    for m in PAGE_TOK_RE.finditer(src):
        tok = m.group(0)
        if not UNIT_OPEN_RE.match(tok):
            prev = tok
            continue
        # 是框：判斷上方
        need = False
        if prev is not None:
            # 2026-12-17 修：前一個 token 是獨立空行 <li ...blankline>（不屬於任何 ul）→ 已補過，不要再補
            if prev.startswith('<li') and 'blankline' in prev[:200]:
                need = False
            elif prev.startswith('<ul'):
                # 前一個清單裡沒版面內容（只有空行 li）→ 不算一般文字
                has_text = bool(re.search(r'<li(?![^>]*class="[^"]*blankline)[^>]*>', prev))
                need = has_text
                # 2026-12-19 21:24 孝瓏：「如果上方有窗口文字區，頂端不需空行」
                # 前一個清單之前（或之中）就是影片窗口（ytframe/srcframe）→ 不補空行
                if need and ('ytframe' in prev or 'srcframe' in prev
                             or 'ytframe' in src[max(0, m.start() - len(prev) - 600):m.start()]
                             or 'srcframe' in src[max(0, m.start() - len(prev) - 600):m.start()]):
                    need = False
                # 清單末端已在 ul 內放了空行（u4-before-unit blankline 或一般 blankline）→ 已補過
                if need and re.search(r'<li[^>]*blankline[^>]*>\s*(?:&nbsp;)?\s*</li>\s*</ul>\s*$', prev):
                    need = False
                # 空行放在 </ul> 之後（<li class="blankline">）→ 也算已補過
                if need and re.search(r'</ul>\s*<li[^>]*blankline', src[m.start() - len(prev):m.start()]):
                    need = False
            elif prev.startswith('<li'):
                need = 'blankline' not in prev[:120]
                # 這一頁很多頁面把空行放在 </ul> 之後（<li class="blankline">）→ 已補過就不重複
                if need and re.search(r'</ul>\s*<li[^>]*blankline', src[m.start() - len(prev):m.start()]):
                    need = False
            elif prev.startswith('<div class="adsec'):
                need = False
            elif prev.startswith('<div class="unit'):
                # 框〈緊接〉框（如 故事標題 → 哥哥姐姐）→ 不動，只由 adsec／既有規則處理
                need = False
        if need:
            out.append(src[last:m.start()])
            out.append(BLANK_LI)
            out.append('\n')
            last = m.start()
            fixed += 1
        prev = tok
    out.append(src[last:])
    return ''.join(out), fixed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    args = ap.parse_args()
    files = glob.glob(os.path.join(SITE, '**', 'index.html'), recursive=True)
    files = [f for f in files if '/.aside-backup/' not in f]
    stat = {}
    fixed = []
    noframe = 0
    for f in files:
        try:
            r = process(f, args.apply)
        except Exception as e:
            stat['error'] = stat.get('error', 0) + 1
            print('ERR', f, e)
            continue
        try:
            rb = fill_blank_lines(f, args.apply)
        except Exception as e:
            stat['error'] = stat.get('error', 0) + 1
            print('ERR(blank)', f, e)
            rb = None
        if rb:
            stat['blank-filled'] = stat.get('blank-filled', 0) + 1
            fixed.append(rb)
        if not r:
            continue
        st = r['status']
        stat[st] = stat.get(st, 0) + 1
        if st == 'fixed':
            fixed.append(r)
            if args.limit and len(fixed) >= args.limit:
                pass
    print('掃描曲目頁:', len(files))
    print('統計:', stat)
    print("補空行總數:", sum(r.get("blanks", 0) for r in fixed))
    for r in fixed[:10]:
        print(' 修正:', os.path.basename(os.path.dirname(r['path'])),
              ('移除重複窗口 ' if r.get('dropped') else ''),
              (f"補空行 x{r['blanks']}" if r.get('blanks') else ''))
    print('模式:', 'APPLY' if args.apply else 'DRY-RUN（加 --apply 才會寫入）')


if __name__ == '__main__':
    main()
