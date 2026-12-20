#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_tonghua_labels.py — YOYO童話世界 曲目頁「使用作品」段落標記同步器
（2026-12-16 孝瓏定案：「把這個規則寫進網站同步器，不是你」）

規則（孝瓏 2026-12-16 19:19~19:30 連續指正後定案，以作品頁實際排版為唯一依據）：
  1. 段落由作品頁的「故事名 unit（div.unit[data-label]）」決定；
     data-label 是「哥哥姐姐」「廣告後片段」時不算換故事。
  2. 小標片段：「哥哥姐姐」／「動畫」都是在故事名底下的一種片段，由對應的 data-label 框決定
     （2026-12-20 孝瓏：曲目頁標記要與作品頁段落同步，例「雷力的運動鞋 動畫」）：
     - data-label="哥哥姐姐" 框之後的曲目 → 標「故事名 哥哥姐姐」
     - data-label="動畫" 框之後的曲目 → 標「故事名 動畫」
     - 片段一直延續到下一個標籤框或空行（下一個 label 會重置）
     ⚠️ 空行之後在同一故事內的其他曲目 → 只標「故事名」。
  3. 同一首歌在同一集出現多次（不同段落）→ 全部列出，用「、」分隔，順序照作品頁出現次序。
  4. 片頭曲／片尾曲 段內的曲目 → 標「片頭曲」／「片尾曲」；
     若同一首歌也在故事段出現（例 Coconut Island）→ 故事標記在前、片尾曲在後（「賴床大王阿米、片尾曲」）。
  5. 曲目頁上的作品連結文字要用來判定「是哪一集」，不要靠 <li> 內的 h1。
  6. 只改「YOYO童話世界 第NN集」那一列；其他節目／其他集數的 <li> 不動。

用法（在 網站demo2/ 下）：
    python3 bin/sync_tonghua_labels.py            # 預覽（dry-run，只列差異統計）
    python3 bin/sync_tonghua_labels.py --apply     # 寫入（走 safe_html）
    python3 bin/sync_tonghua_labels.py --ep 7     # 只處理第07集（可重複 --ep）
    python3 bin/sync_tonghua_labels.py --report   # 只統計（不列逐筆）
"""
import argparse
import glob
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'music')
# 2026-12-19 英文化：yoyo童話世界 → company/YOYOTV/YOYO-World-of-Fairy-Tale/EP01…（舊路徑留作 fallback）
SHOW_DIR = os.path.join(SITE, 'company', 'YOYOTV', 'YOYO-World-of-Fairy-Tale')
SHOW_DIR_OLD = os.path.join(SITE, 'YOYOTV', 'yoyo童話世界')
LIB_DIR = os.path.join(SITE, 'library')
SHOW_PREFIX = 'YOYO童話世界'
# 「故事」小標（2026-12-20 孝瓏要求新增）不能當故事名 → 只改標記時寫話
SKIP_LABELS = ('哥哥姐姐', '廣告後片段', '動畫')
HEAD_TAIL_LABELS = ('片頭曲', '片尾曲')
# 2026-12-20：小標框 → 段落標記後綴（孝瓏：「標記要與作品頁段落同步」，例：雷力的運動鞋 動畫）
SUBTAIL_LABELS = ('哥哥姐姐', '動畫')

TOKEN = re.compile(
    r'<div class="blankline"'
    r'|<li[^>]*class="[^"]*blankline[^"]*"'
    r'|<div class="unit[^>]*data-label="([^"]*)"'
    r'|>([^<>]+ - [^<>]+)</a><span class="lbl">'
)
LI_RE = re.compile(r'<li[^>]*>(?:(?!</li>).)*?</li>', re.S)
LBL_RE = re.compile(r'<span class="lbl">（[^<]*）</span>')
EP_IN_TITLE = re.compile(r'第\s*0*(\d+)\s*集')


def parse_work_page(ep_dir):
    """作品頁 → {曲名lower: [標記,...]}（照作品頁出現次序）"""
    h = open(os.path.join(ep_dir, 'index.html'), encoding='utf-8').read()
    segs = {}
    cur = None       # 當前故事名（或 片頭曲／片尾曲）
    sub = None       # 目前片段的小標後綴（'哥哥姐姐' / '動畫' / None）
    for m in TOKEN.finditer(h):
        txt = m.group(0)
        if txt.startswith('<div class="blankline"') or 'blankline' in txt[:60]:
            sub = None                    # 空行 → 片段結束（故事不變）
        elif m.group(1) is not None:
            lab = m.group(1)
            if lab not in SKIP_LABELS:
                cur = lab
                sub = None
            if lab in SUBTAIL_LABELS:
                sub = lab
            elif lab == '廣告後片段':
                sub = None
        elif m.group(2) is not None:
            name = html.unescape(m.group(2).split(' - ')[0]).strip()
            if cur is None:
                continue
            if cur in HEAD_TAIL_LABELS:
                lab = cur
            elif sub:
                lab = cur + ' ' + sub
            else:
                lab = cur
            key = name.lower()
            segs.setdefault(key, [])
            if lab not in segs[key]:
                segs[key].append(lab)
    return segs


def build_plans(only_eps=None):
    """回傳 {ep:int: {曲名lower: [標記,...]}, ...}"""
    plans = {}
    if os.path.isdir(SHOW_DIR):
        for d in sorted(glob.glob(os.path.join(SHOW_DIR, 'EP*'))):
            mm = re.search(r'EP0*(\d+)', os.path.basename(d))
            if not mm or not os.path.exists(os.path.join(d, 'index.html')):
                continue
            ep = int(mm.group(1))
            if only_eps and ep not in only_eps:
                continue
            plans[ep] = parse_work_page(d)
    else:
        for d in sorted(glob.glob(os.path.join(SHOW_DIR_OLD, 'yoyo童話世界-第*'))):
            mm = re.search(r'第0*(\d+)集', os.path.basename(d))
            if not mm or not os.path.exists(os.path.join(d, 'index.html')):
                continue
            ep = int(mm.group(1))
            if only_eps and ep not in only_eps:
                continue
            plans[ep] = parse_work_page(d)
    return plans


def find_tname_in_file(h):
    """拿曲目頁自己的曲名（<h1>）"""
    m = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    if not m:
        return None
    t = re.sub(r'<[^>]+>', '', m.group(1))
    return html.unescape(t).strip()


def norm_tname(t):
    """曲名正規化比對：去掉作者、去空白、去大小寫"""
    t = html.unescape(t)
    t = re.sub(r'\s+-\s+.*$', '', t)
    return re.sub(r'\s+', ' ', t).strip().lower()


def process_page(path, plans, apply, report_only):
    """回傳 (改動筆數, 差異明細list, 無法判定list)"""
    h = open(path, encoding='utf-8').read()
    if SHOW_PREFIX + ' 第' not in h and SHOW_PREFIX + '第' not in h:
        return 0, [], []
    tname_page = find_tname_in_file(h)
    if not tname_page:
        return 0, [], []
    key = norm_tname(tname_page)
    changed = 0
    diff = []
    unknown = []
    for li in LI_RE.finditer(h):
        s = li.group(0)
        plain = html.unescape(re.sub(r'<[^>]+>', '', s))
        if SHOW_PREFIX not in plain:
            continue
        mm = EP_IN_TITLE.search(plain)
        if not mm:
            continue
        ep = int(mm.group(1))
        labels = plans.get(ep, {}).get(key)
        if labels is None:
            # 曲名在作品頁找不到 → 跳過（不亂改），記錄
            if ep in plans:
                unknown.append((path, ep, tname_page))
            continue
        want = '、'.join(labels)
        cur_m = LBL_RE.search(s)
        cur = None
        if cur_m:
            cur = re.sub(r'^<span class="lbl">（|）</span>$', '', cur_m.group(0))
        if cur == want:
            continue
        changed += 1
        diff.append((path, ep, tname_page, cur, want))
        if apply and not report_only:
            if cur_m:
                ns = s.replace(cur_m.group(0), '<span class="lbl">（%s）</span>' % want, 1)
            else:
                ns = re.sub(r'</a>(?!<span class="lbl">)',
                            '</a><span class="lbl">（%s）</span>' % want, s, count=1)
            h = h.replace(s, ns, 1)
    if apply and not report_only and changed:
        if safe_write:
            safe_write(path, h)
        else:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(h)
    return changed, diff, unknown


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true', help='實際寫入')
    ap.add_argument('--report', action='store_true', help='只統計，不列明細')
    ap.add_argument('--ep', action='append', type=int, help='只處理指定集數（可重複）')
    args = ap.parse_args()

    only = set(args.ep) if args.ep else None
    plans = build_plans(only_eps=only)
    print('作品頁解析：%d 集' % len(plans))

    total_changed = 0
    total_diff = []
    total_unknown = []
    n_files = 0
    for p in glob.glob(os.path.join(LIB_DIR, '**', 'index.html'), recursive=True):
        ch, diff, unk = process_page(p, plans, args.apply, args.report)
        if ch or unk:
            n_files += 1
        total_changed += ch
        total_diff += diff
        total_unknown += unk

    print('模式:', 'APPLY' if args.apply else 'DRY-RUN（加 --apply 才寫入）')
    print('需修改：%d 筆 / %d 頁' % (total_changed, n_files))
    if total_diff and not args.report:
        for d in total_diff[:60]:
            print(' -', os.path.relpath(d[0], ROOT), '| 第%d集' % d[1], '|', d[2], '|',
                  '（%s）' % (d[3] if d[3] is not None else '—'), '→', '（%s）' % d[4])
        if len(total_diff) > 60:
            print('  … 還有 %d 筆' % (len(total_diff) - 60))
    if total_unknown:
        print('無法判定（曲名在作品頁找不到，跳過）：%d 筆' % len(total_unknown))
        for u in total_unknown[:20]:
            print('  ?', os.path.relpath(u[0], ROOT), '| 第%d集' % u[1], '|', u[2])


if __name__ == '__main__':
    main()
