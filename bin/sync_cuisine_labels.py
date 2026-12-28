#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_cuisine_labels.py — 料理甜甜圈（Cuisine-Donut）「段落標記」同步器

孝瓏 2026-12-27 19:02：
  「料理甜甜圈 第2季同步器，第2季 The Whizzer 曲目頁要標記開場，Mr Digital 要標記材料，
    The Whelk 標記美味開動，Trample 要標記回顧，空行後的曲目頁只顯示作品而不標記，
    另外 The Whizzer 與下面的曲目要空行，像料理甜甜圈 第2季 第52集 布丁蛋糕
    The Whizzer 和 Bubble And Squeak 中間要空行」

規則（以「作品頁（集數頁）實際排版」為唯一依據，沿用 sync_qle_labels.py 的精神）：

一、段落標記（曲目頁「使用作品」列的 <span class="lbl">）
  1. 段落 = 集數頁裡的 <div class="unit sm" data-label="開場|材料|美味開動|回顧">（小標列）
     → 小標之後、下一個小標之前的曲目，都屬該段落
  2. **空行（<div class="blankline"> 或 <li class="…blankline">）之後、且該位置沒有新的小標**的曲目
     → 只顯示作品（曲名連結），**不加標記**（該曲目頁的這一列 lbl 要移除）
  3. 曲目頁那一列若已有標記但不屬於該段落（或該段落已變）→ 改成正確的；
     同曲目在別集出現，各集標記獨立（用、分隔、照集數排序）
  4. 只會是四個段落名之一（開場／材料／美味開動／回顧）；其他節目的小標（片頭曲、片尾曲…）不在本同步器範圍

二、集數頁空行（孝瓏：「The Whizzer 與下面的曲目要空行」）
  · 小標列的「同段落第二首之後」…也就是：**段落第一首（小標列）之後 直接接下一首曲目 → 中間要有一個空行**
    正樣板（料理甜甜圈 S3/EP01、S2/EP01）：
      <li><div class="unit sm" data-label="開場">開場</div>…The-Whizzer…</li></ul><div class="blankline">&nbsp;</div><ul class="entries">…
    或同一個 ul 內：<li …>第一首</li><li class="u4-after-unit blankline" …>&nbsp;</li><li …>第二首</li>
  · 缺的就補 <li class="u4-after-unit blankline" style="list-style:none;border:0">&nbsp;</li>（同 ul 內）
  · 不在這裡處理「小標上方空行」（那是 sync_unit_blanklines.py 的工作）

用法（在 網站demo2/ 下）：
    python3 bin/sync_cuisine_labels.py              # 預覽（dry-run）
    python3 bin/sync_cuisine_labels.py --apply      # 寫入（safe_write）
    python3 bin/sync_cuisine_labels.py --report     # 只統計，不列明細
    python3 bin/sync_cuisine_labels.py --season S2  # 只處理某一季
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
CD_DIR = os.path.join(SITE, 'company', 'YOYOTV', 'Cuisine-Donut')
LIB_DIR = os.path.join(SITE, 'library')

# 本同步器認的段落名（料理甜甜圈的四大段落）
UNITS = ('開場', '材料', '美味開動', '回顧')
UNIT_SET = set(UNITS)

BLANK_VIS = ('<li class="u4-after-unit blankline" style="list-style:none;border:0">'
             '&nbsp;</li>')

LI_RE = re.compile(r'<li\b[^>]*>.*?</li>', re.S)
UL_RE = re.compile(r'(<ul class="entries">)(.*?)(</ul>)', re.S)
WL_RE = re.compile(r'data-wl="([^"]+)"')
LBL_RE = re.compile(r'<span class="lbl">（[^<）]*）(?:</span>)?')
UNIT_RE = re.compile(r'<div class="unit sm" data-label="([^"]*)">')


def _wl_of(li):
    m = WL_RE.search(li)
    return m.group(1) if m else None


def _is_blank_li(li):
    head = li.split('>')[0]
    return 'blankline' in head


def _is_track_li(li):
    """真的曲目列（有 data-wl、不是空行）"""
    return bool(WL_RE.search(li)) and not _is_blank_li(li)


# ────────────────────────────── ① 讀集數頁（作品頁）→ 曲目 → 段落 ──────────────────────────────
def parse_episode(path):
    """回傳 (labels: {data_wl: label or None}, missing_blank: [data_wl])

    labels 值：段落名（開場…）或 None（＝空行後無小標 → 只顯示作品、不標記）
    """
    h = open(path, encoding='utf-8').read()
    i = h.find('<div class="album-card"')
    j = h.find('</main>')
    seg = h[i:j] if i >= 0 and j > i else h
    labels = {}
    missing_blank = []
    cur = None            # 目前段落（小標）
    after_blank = True    # 是否剛過空行／還沒進任何小標 → 之後的曲目無標記
    # 跨 ul 的 <div class="blankline"> 也要算空行 → 依 UL/blankline 出現順序走
    prev_end = i
    for um in UL_RE.finditer(seg):
        inner = um.group(2)
        between = seg[prev_end:um.start()]
        if 'class="blankline"' in between:
            after_blank = True
            cur = None
        prev_end = um.end()
        lis = LI_RE.findall(inner)
        prev_was_first = False
        for k, li in enumerate(lis):
            if _is_blank_li(li):
                # 2026-12-28 孝瓏 S3：「空行後的曲目頁只顯示作品而不加標記」
                #   → 空行之後的曲目＝無標記，直到下一個小標（.unit sm）出現。
                #   ⚠️ 例外：小標段「第一首」後的空行只是排版
                #     （S3 開場＝Aroony → 空行 → Top Of The Morning，兩首都標開場）
                after_blank = True
                prev_was_first = False
                continue
            wl = _wl_of(li)
            if not wl:
                continue
            um_ = UNIT_RE.search(li)
            if um_:
                lab = um_.group(1).strip()
                if lab in UNIT_SET:
                    cur = lab
                    after_blank = False
                else:
                    # 不是四大段落（例：片頭曲）→ 不在本同步器範圍 → 標 MISSING（apply 端跳過）
                    cur = 'MISSING'
                    after_blank = False
                labels[wl] = cur
                prev_was_first = True    # 小標列＝段落第一首
                continue
            # 一般曲目列
            if prev_was_first:
                # 段落第一首之後直接接第二首 → 中間要空行（孝瓏 12-27：The Whizzer 下面要空行）
                # ⚠ 2026-12-28 孝瓏 S3：開場段有兩首都要標（Aroony、Top Of The Morning）
                #   → 同段第二首「也有標記」＝本來就同段，不用補空行（S3 全季不補）
                #   只在「第二首不標（空行後無標記）」時才算缺空行 → 先記下，後頭再濾
                missing_blank.append(wl)
                prev_was_first = False
                labels[wl] = cur
                continue
            labels[wl] = None if after_blank else cur
    # 跨 ul 的「小標列之後」也視為第一首（ul 結束→blankline→下個 ul）
    # 2026-12-28 孝瓏 S3：同段多首都標（開場 Aroony＋Top Of The Morning）→ S3 不需補空行
    if 'S3' in path.replace(os.sep, '/'):
        missing_blank = []
    return labels, missing_blank


def build_plans(season='S2'):
    """走各集數頁 → {data_wl: {ep_rel: label or None}}，同時收集要補空行的頁

    孝瓏 2026-12-27：「料理甜甜圈 第2季同步器」→ 預設只吃 S2（--season all 才跑全季）
    """
    plans = {}
    blanks = {}   # ep_path → [data_wl, …]
    for ep in sorted(glob.glob(os.path.join(CD_DIR, 'S*', 'EP*', 'index.html'))):
        parts = ep.split(os.sep)
        s = parts[-3]
        if season and season != 'all' and s != season:
            continue
        labels, mb = parse_episode(ep)
        if mb:
            blanks[ep] = mb
        for wl, lab in labels.items():
            plans.setdefault(wl, {})[ep] = lab
    return plans, blanks


# ────────────────────────────── ② 集數頁補空行 ──────────────────────────────
def fix_episode_blanks(path, wls):
    """在「段落第一首（小標列）」與其後第一首曲目之間補空行（同 ul 內補 u4-after-unit blankline）"""
    h = open(path, encoding='utf-8').read()
    changed = 0

    def fix_ul(m):
        nonlocal changed
        inner = m.group(2)
        parts = []
        last = 0
        lis = list(LI_RE.finditer(inner))
        need_after = False
        for k, lm in enumerate(lis):
            li = lm.group(0)
            parts.append(inner[last:lm.start()])
            last = lm.end()
            if need_after and not _is_blank_li(li) and _wl_of(li):
                parts.append(BLANK_VIS)
                changed += 1
                need_after = False
            parts.append(li)
            wl = _wl_of(li)
            if um_ := UNIT_RE.search(li):
                lab = um_.group(1).strip()
                # 小標列＝段落第一首 → 下一個非空行曲目列之前要空行
                need_after = (lab in UNIT_SET) and bool(wl)
                if not need_after:
                    pass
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


# ────────────────────────────── ③ 曲目頁（library）標記同步 ──────────────────────────────
EPH_CACHE = {}
_TRACKS = {}


def _norm_name(x):
    x = x.replace('（', '(').replace('）', ')')
    return re.sub(r'\s+', ' ', x).strip().lower()


def _ep_tracks(eph):
    """集數頁 → [(data-wl, 曲名)]（wlname 文字「曲名 - 作者」取前面那段）"""
    key = id(eph)
    if key in _TRACKS:
        return _TRACKS[key]
    out = []
    for m in re.finditer(r'data-wl="([^"]+)"[^>]*class="wlname">([^<]*)<', eph):
        out.append((m.group(1), html.unescape(m.group(2)).split(' - ')[0].strip()))
    if not out:
        for m in re.finditer(r'class="wlname"[^>]*>([^<]*)<', eph):
            pass
    _TRACKS[key] = out
    return out


def ep_sort_key(p):
    m = re.search(r'/S(\d+)/EP(\d+)/', p.replace(os.sep, '/'))
    return (int(m.group(1)), int(m.group(2))) if m else (999, 999)


def apply_track_page(path, plans, apply, report_only):
    h = open(path, encoding='utf-8').read()
    if 'Cuisine-Donut/' not in h:
        return 0, []
    hm = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    if not hm:
        return 0, []
    # 這是曲目頁（有 albumartist、無 albumhero）
    if 'class="albumartist"' not in h or 'albumhero' in h:
        return 0, []
    # 先切出 body 內的 <li>（避免吃到 <head> 裡 <link …>…</li> 的跨段誤配）
    body_i = h.find('<main')
    body_j = h.find('</main>')
    if body_i < 0:
        return 0, []
    head_part, body_part = h[:body_i], h[body_i:body_j if body_j > 0 else len(h)]
    new_body = body_part
    changed = 0
    diff = []
    name_path = os.path.basename(os.path.dirname(path))   # 曲目頁自己的 slug
    for li in re.findall(r'<li\b[^>]*>(?:(?!</li>).)*</li>', body_part, re.S):
        if 'Cuisine-Donut/' not in li:
            continue
        am = re.search(r'href="([^"]+)"', li)
        if not am:
            continue
        href = html.unescape(am.group(1)).split('#')[0].split('?')[0]
        if 'Cuisine-Donut/' not in href:
            continue
        rel = urllib.parse.unquote(href)
        rel = rel[len('/Knowledge-platform.com/'):] if rel.startswith('/Knowledge-platform.com/') else rel.strip('/')
        ep = os.path.normpath(os.path.join(ROOT, rel, 'index.html'))
        # 這首曲子在該集頁的段落判定（曲目頁那列本身沒有 data-wl）：
        #   用該集頁的 data-wl → 曲名（wlname 文字「曲名 - 作者」的曲名）比對曲目頁 <h1>
        lab = 'MISSING'
        eph = EPH_CACHE.get(ep)
        if eph is None:
            eph = EPH_CACHE[ep] = open(ep, encoding='utf-8').read() if os.path.exists(ep) else ''
        tname = _norm_name(html.unescape(re.sub(r'<[^>]+>', '', hm.group(1))).split(' - ')[0])
        for wl, nm in _ep_tracks(eph):
            if _norm_name(nm) != tname and _norm_name(nm) != _norm_name(html.unescape(re.sub(r'<[^>]+>', '', hm.group(1)))):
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
        want = lab  # None＝不標記（空行後、無小標的曲目）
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
    ap.add_argument('--season', default='S2', help='預設 S2（料理甜甜圈 第2季）；all＝全部季')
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
        if 'Cuisine-Donut/' not in h:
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
