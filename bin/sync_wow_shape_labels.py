#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_wow_shape_labels.py — YOYO點點名「圖像單元（shape）」曲目頁段落標記同步器

孝瓏 2026-12-27 13:55 指定：
  · 作品頁 music/company/YOYOTV/YOYO-Roll-Call/shape/<單元>/（例 WOW-1 = YOYO點點名 WOW(1)）
  · 規則（照 WOW 信箱／童話世界同步器同一個精神，以作品頁實際排版為唯一依據）：
      1. <span class="role">標題</span> 那首 → 標（標題）
      2. 作品頁沒有大框／小框（只有 role）→ 其餘曲目一律「只顯示作品，不加標記」
  · ⚠️ 只認 shape/ 路徑的作品頁；WOW信箱（unit/WOW-Mailbox）、童話世界、巧連智等其他節目
    不在此同步器範圍（孝瓏：加入同步器，但與其他作品不相通）

用法（在 網站demo2/ 下）：
    python3 bin/sync_wow_shape_labels.py            # dry-run 預覽
    python3 bin/sync_wow_shape_labels.py --apply     # 寫入（safe_html）
    python3 bin/sync_wow_shape_labels.py --report    # 只統計
"""
import argparse
import glob
import html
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
SHAPE_DIR = os.path.join(SITE, 'company', 'YOYOTV', 'YOYO-Roll-Call', 'shape')
LIB_DIR = os.path.join(SITE, 'library')

LI_RE = re.compile(r'<li[^>]*>(?:(?!</li>).)*?</li>', re.S)
LBL_RE = re.compile(r'<span class="lbl">（[^<）]*）(?:</span>)?')
ROLE_HEAD = re.compile(r'<span class="role">\s*標題\s*</span>.*?class="wlname">([^<]*)</a>')


def parse_work_page(ep_dir):
    """作品頁 → {曲名lower: '標題'}（role 標題 段內、空行前的曲目才算標題；空行後只顯示作品）"""
    h = open(os.path.join(ep_dir, 'index.html'), encoding='utf-8').read()
    out = {}
    for m in ROLE_HEAD.finditer(h):
        name = html.unescape(m.group(1)).split(' - ')[0].strip().lower()
        if name:
            out[name] = '標題'
    # 空行（blankline）之後的曲目再抓到的標題要去掉
    seg = h
    for mm in re.finditer(r'<li[^>]*class="[^"]*blankline', h):
        pass
    # 逐段：以 blankline li 為界，只有第一段（空行前）的 role 標題有效
    parts = re.split(r'<li[^>]*class="[^"]*blankline[^>]*>.*?</li>', h, flags=re.S)
    out = {}
    if parts:
        for m in ROLE_HEAD.finditer(parts[0]):
            name = html.unescape(m.group(1)).split(' - ')[0].strip().lower()
            if name:
                out[name] = '標題'
    return out


def build_plans():
    plans = {}
    for d in sorted(glob.glob(os.path.join(SHAPE_DIR, '*'))):
        if not os.path.isfile(os.path.join(d, 'index.html')):
            continue
        key = '/Knowledge-platform.com/music/company/YOYOTV/YOYO-Roll-Call/shape/' + os.path.basename(d) + '/'
        plans[key] = parse_work_page(d)
    return plans


def process_page(path, plans, apply, report_only):
    h = open(path, encoding='utf-8').read()
    if '/YOYO-Roll-Call/shape/' not in h:
        return 0, [], []
    m = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    if not m:
        return 0, [], []
    tname = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip().lower()
    changed = 0
    diff = []
    for li in LI_RE.finditer(h):
        s = li.group(0)
        mm = re.search(r'href="(/Knowledge-platform\.com/music/company/YOYOTV/YOYO-Roll-Call/shape/[^"/]+)', s)
        if not mm:
            continue
        key = mm.group(1) + '/'
        want = plans.get(key, {}).get(tname) or ''
        cur_m = LBL_RE.search(s)
        cur = None
        if cur_m:
            cur = re.sub(r'^<span class="lbl">（|）(?:</span>)?$', '', cur_m.group(0))
        if (cur or '') == want:
            continue
        changed += 1
        diff.append((path, cur, want))
        if apply and not report_only:
            if cur_m:
                if want:
                    nli = s.replace(cur_m.group(0), '<span class="lbl">（%s）</span>' % want, 1)
                else:
                    nli = s.replace(cur_m.group(0), '', 1)
            else:
                nli = re.sub(r'</a>(?!<span class="lbl">)',
                             '</a><span class="lbl">（%s）</span>' % want, s, count=1) if want else s
            h = h.replace(s, nli, 1)
    if apply and not report_only and changed:
        if safe_write:
            safe_write(path, h)
        else:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(h)
    return changed, diff, []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--report', action='store_true')
    args = ap.parse_args()
    plans = build_plans()
    print('shape 作品頁解析：%d 頁' % len(plans))
    total = 0
    diffs = []
    nf = 0
    for f in glob.glob(os.path.join(LIB_DIR, '**', 'index.html'), recursive=True):
        ch, diff, _ = process_page(f, plans, args.apply, args.report)
        total += ch
        diffs += diff
        if ch:
            nf += 1
    print('模式:', 'APPLY' if args.apply else 'DRY-RUN')
    print('需修改：%d 筆 / %d 頁' % (total, nf))
    if diffs and not args.report:
        for d in diffs[:40]:
            print(' -', os.path.relpath(d[0], ROOT), '|', d[1], '→', d[2] or '（不加標記）')


if __name__ == '__main__':
    main()
