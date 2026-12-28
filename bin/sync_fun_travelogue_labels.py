#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_fun_travelogue_labels.py — YOYO嘻遊記（YOYO-Fun-Travelogue）第05季 段落標記同步器

孝瓏 2026-12-28 09:46：
  「YOYO嘻遊記 第05季同步器，Beat Bodge 曲目頁標記片頭曲，Caribbean Cocktail 標記片尾曲，
    Luv Conga 標記下段預告，Beat Bodge 與下面曲目要空行」

（同 sync_cuisine_labels.py 的精神：以「作品頁（集數頁）實際排版」為唯一依據，不人工逐筆）

一、曲目頁「使用作品」列的 <span class="lbl">（段落標記）
  1. 段落 = 集數頁的 <div class="unit sm" data-label="片頭曲">／<div class="unit sm"
     data-label="片尾曲">／<span class="role">下段預告</span>
  2. 空行（<div class="blankline"> 或 <li class="…blankline">）之後的曲目 → 不標記（只顯示作品）
  3. 同一首在別集出現，各集標記獨立（用「、」分隔、照集數排序）→ 由 sync_usage_order 處理排序
  4. 只改「指向 YOYO-Fun-Travelogue 第05季集數頁」的 <li>，其他節目／其他季不動

二、集數頁空行（孝瓏：「Beat Bodge 與下面曲目要空行」）
  · 片頭曲那列（<li class="r-intro">…Beat Bodge…</li>）後面、若直接接曲目列
    → 補一個空行 <li class="u4-after-unit blankline" style="list-style:none;border:0">&nbsp;</li>
  · 已在「不同 ul + <div class="blankline">」格式的（EP01／EP03）不重複補

用法（在 網站demo2/ 下）：
    python3 bin/sync_fun_travelogue_labels.py              # 預覽（dry-run）
    python3 bin/sync_fun_travelogue_labels.py --apply       # 寫入（safe_write）
    python3 bin/sync_fun_travelogue_labels.py --report      # 只統計
    python3 bin/sync_fun_travelogue_labels.py --season S5   # 預設 S5
之後請接跑：python3 bin/sync_usage_order.py --apply
"""
import argparse
import glob
import html
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'music')
FT_DIR = os.path.join(SITE, 'company', 'YOYOTV', 'YOYO-Fun-Travelogue')
LIB_DIR = os.path.join(SITE, 'library')

BLANK_VIS = ('<li class="u4-after-unit blankline" style="list-style:none;border:0">'
             '&nbsp;</li>')

LI_RE = re.compile(r'<li\b[^>]*>.*?</li>', re.S)
UL_RE = re.compile(r'(<ul class="entries">)(.*?)(</ul>)', re.S)
WL_RE = re.compile(r'data-wl="([^"]+)"')
LBL_RE = re.compile(r'<span class="lbl">（[^<）]*）(?:</span>)?')
UNIT_SM_RE = re.compile(r'<div class="unit sm" data-label="([^"]*)">')
ROLE_RE = re.compile(r'<span class="role">([^<]*)</span>')

# 只認這三個段落名（片頭曲／片尾曲／下段預告）
UNITS = ('片頭曲', '片尾曲', '下段預告')
UNIT_SET = set(UNITS)


def _wl_of(li):
    m = WL_RE.search(li)
    return m.group(1) if m else None


def _is_blank_li(li):
    head = li.split('>')[0]
    # blankline／u4-pre-unit-blank 都算「空行那一列」
    return 'blankline' in head or 'pre-unit-blank' in head


# ────────────────────────────── ① 讀集數頁 → 曲目 → 段落 ──────────────────────────────
def parse_episode(path):
    """回傳 (labels: {data_wl: label or None}, missing_blank: [data_wl])

    labels 值：段落名（片頭曲／片尾曲／下段預告）或 None（空行後／不在這三段 → 不標記）
    """
    h = open(path, encoding='utf-8').read()
    i = h.find('<div class="album-card"')
    j = h.find('</main>')
    seg = h[i:j] if i >= 0 and j > i else h
    labels = {}
    missing_blank = []
    cur = None
    after_blank = True
    prev_end = 0
    for um in UL_RE.finditer(seg):
        inner = um.group(2)
        between = seg[prev_end:um.start()]
        if 'class="blankline"' in between:
            after_blank = True
            cur = None
        prev_end = um.end()
        lis = LI_RE.findall(inner)
        prev_was_intro = False
        for li in lis:
            if _is_blank_li(li):
                after_blank = True
                prev_was_intro = False
                continue
            wl = _wl_of(li)
            if not wl:
                continue
            usm = UNIT_SM_RE.search(li)
            role = ROLE_RE.search(li)
            lab = None
            if usm:
                lab = html.unescape(usm.group(1)).strip()
            elif role:
                lab = html.unescape(role.group(1)).strip()
            if lab is not None:
                if lab in UNIT_SET:
                    cur = lab
                    after_blank = False
                    labels[wl] = cur
                    prev_was_intro = (lab == '片頭曲')
                else:
                    # 別的段落（集名等）→ 不在這三段範圍 → 之後的曲目也不標
                    cur = None
                    after_blank = False
                    labels[wl] = None
                    prev_was_intro = False
                continue
            if prev_was_intro:
                # 片頭曲第一列之後直接接曲目 → 中間要空行
                missing_blank.append(wl)
                prev_was_intro = False
            labels[wl] = None if after_blank else (cur if cur in UNIT_SET else None)
    return labels, missing_blank


def build_plans(season='S5'):
    """走各集數頁 → {data_wl: {ep_path: label}}，同時收集要補空行的頁"""
    plans = {}
    blanks = {}
    for ep in sorted(glob.glob(os.path.join(FT_DIR, 'S*', 'EP*', 'index.html'))):
        parts = ep.split(os.sep)
        s = parts[-3]
        if season and season != 'all' and s != season:
            continue
        labels, mb = parse_episode(ep)
        if mb:
            blanks[ep] = mb
        for wl, lab in labels.items():
            if lab is None:
                continue
            plans.setdefault(wl, {})[ep] = lab
    return plans, blanks


# ────────────────────────────── ② 集數頁補空行 ──────────────────────────────
def fix_episode_blanks(path, wls):
    """在片頭曲那一列與其後第一首曲目之間補空行"""
    h = open(path, encoding='utf-8').read()
    changed = 0

    def fix_ul(m):
        nonlocal changed
        inner = m.group(2)
        if 'data-label="片頭曲"' not in inner:
            return m.group(0)
        lis = list(LI_RE.finditer(inner))
        parts = []
        last = 0
        need_after = False
        for lm in lis:
            li = lm.group(0)
            parts.append(inner[last:lm.start()])
            last = lm.end()
            if need_after and not _is_blank_li(li) and _wl_of(li):
                parts.append(BLANK_VIS)
                changed += 1
                need_after = False
            parts.append(li)
            if 'data-label="片頭曲"' in li:
                need_after = True
            elif _is_blank_li(li):
                need_after = False
        parts.append(inner[last:])
        return m.group(1) + ''.join(parts) + m.group(3)

    new = UL_RE.sub(fix_ul, h)
    if new != h:
        if safe_write:
            safe_write(path, new)
        else:
            open(path, 'w', encoding='utf-8').write(new)
    return changed


# ────────────────────────────── ③ 曲目頁標記同步 ──────────────────────────────
EPH_CACHE = {}


def _norm_name(x):
    x = x.replace('（', '(').replace('）', ')')
    return re.sub(r'\s+', ' ', x).strip().lower()


def _ep_tracks(eph):
    out = []
    for m in re.finditer(r'data-wl="([^"]+)"[^>]*class="wlname">([^<]*)<', eph):
        out.append((m.group(1), html.unescape(m.group(2)).split(' - ')[0].strip()))
    return out


def apply_track_page(path, plans, apply, report_only):
    h = open(path, encoding='utf-8').read()
    if 'YOYO-Fun-Travelogue/S5/EP' not in h:
        return 0, []
    hm = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    if not hm:
        return 0, []
    if 'class="albumartist"' not in h or 'albumhero' in h:
        return 0, []
    body_i = h.find('<main')
    body_j = h.find('</main>')
    if body_i < 0:
        return 0, []
    head_part = h[:body_i]
    body_part = h[body_i:body_j if body_j > 0 else len(h)]
    new_body = body_part
    changed = 0
    diff = []
    tname = _norm_name(html.unescape(re.sub(r'<[^>]+>', '', hm.group(1))).split(' - ')[0])
    for li in re.findall(r'<li\b[^>]*>(?:(?!</li>).)*</li>', body_part, re.S):
        am = re.search(r'href="([^"]+)"', li)
        if not am or 'YOYO-Fun-Travelogue/S5/EP' not in li:
            continue
        href = html.unescape(am.group(1)).split('#')[0].split('?')[0]
        if 'YOYO-Fun-Travelogue/S5/EP' not in href:
            continue
        rel = urllib.parse.unquote(href)
        rel = rel[len('/Knowledge-platform.com/'):] if rel.startswith('/Knowledge-platform.com/') else rel.strip('/')
        ep = os.path.normpath(os.path.join(ROOT, rel, 'index.html'))
        lab = 'MISSING'
        eph = EPH_CACHE.get(ep)
        if eph is None:
            eph = EPH_CACHE[ep] = open(ep, encoding='utf-8').read() if os.path.exists(ep) else ''
        for wl, nm in _ep_tracks(eph):
            if _norm_name(nm) != tname:
                continue
            for w2, per_ep in plans.items():
                if ep in per_ep and w2 == wl:
                    lab = per_ep[ep]
                    break
            if lab != 'MISSING':
                break
        if lab == 'MISSING':
            continue
        cur_m = LBL_RE.search(li)
        cur = None
        if cur_m:
            cur = re.sub(r'^<span class="lbl">（|）(?:</span>)?$', '', cur_m.group(0))
        want = lab
        if cur == want:
            continue
        changed += 1
        diff.append((path, cur, want))
        if apply and not report_only:
            if want:
                if cur_m:
                    nli = li.replace(cur_m.group(0), '<span class="lbl">（%s）</span>' % want, 1)
                else:
                    nli = re.sub(r'</a>(?!<span class="lbl">)', '</a><span class="lbl">（%s）</span>' % want, li, count=1)
            else:
                nli = LBL_RE.sub('', li, count=1) if cur_m else li
            new_body = new_body.replace(li, nli, 1)
    new_h = head_part + new_body + (h[body_j:] if body_j > 0 else '')
    if changed and apply and not report_only:
        if safe_write:
            safe_write(path, new_h)
        else:
            open(path, 'w', encoding='utf-8').write(new_h)
    return changed, diff


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--season', default='S5', help='預設 S5（YOYO嘻遊記 第05季）；all＝全部季')
    args = ap.parse_args()

    plans, blanks = build_plans(args.season)
    print('作品頁解析：%d 個曲目（data-wl）' % len(plans))
    print('缺空行的集數頁：%d 頁' % len(blanks))
    if not args.report:
        for p, wls in list(blanks.items())[:30]:
            print('   -', os.path.relpath(p, ROOT), '|', ', '.join(w.split('/')[-1] for w in wls))
    nb = 0
    if args.apply:
        for p in blanks:
            nb += fix_episode_blanks(p, blanks[p])
        print('補空行：%d 列' % nb)

    files = sorted(glob.glob(os.path.join(LIB_DIR, '**', 'index.html'), recursive=True))
    total, ndiff, nf = 0, [], 0
    for f in files:
        try:
            h = open(f, encoding='utf-8').read()
        except Exception:
            continue
        if 'YOYO-Fun-Travelogue/S5/EP' not in h:
            continue
        ch, diff = apply_track_page(f, plans, args.apply, args.report)
        total += ch
        ndiff += diff
        if ch:
            nf += 1
    print('模式:', 'APPLY' if args.apply else 'DRY-RUN')
    print('曲目頁標記需修改：%d 筆 / %d 頁' % (total, nf))
    if ndiff and not args.report:
        for p, cur, want in ndiff[:40]:
            print(' -', os.path.relpath(p, ROOT), '|', cur, '→', want)
        if len(ndiff) > 40:
            print('  … 還有 %d 筆' % (len(ndiff) - 40))


if __name__ == '__main__':
    main()
