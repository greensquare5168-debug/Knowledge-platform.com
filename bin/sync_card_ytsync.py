#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_card_ytsync.py — 品牌頁專輯卡片「徽章同步」總修（孝瓏 2026-12-25 12:11）

孝瓏原話：
  「徽章沒換成yt徽章，應該同步 如果全部都是yt就用yt徽章，如果是有yt又有其他網站要用yt點點點，
    如全部都是非yt網站，就用該網站徽章」

規則（品牌頁卡片 <span class="srcb"> 內）：
  ① 專輯曲目頁來源視窗「全部 YT」            → yt-logo.png（不用 more-src）
  ② 「有 YT 也有其他網站」                     → yt-logo.png + more-src 點點（yt 點點點）
  ③ 「全部非 YT」                              → 該網站徽章（HOST_BADGE / 由 look 對照，無對照就沿用原樣不強改）

既有的 sync_src_badges.py 只修「專輯頁曲目列的徽章」；sync_card_more_src.py 只加/刪 more-src。
兩支都不檢查「卡片徽章本身是否 = 專輯頁第一列徽章」→ 會殘留舊的 upm-mark/apm-mark 或錯誤 yt-logo。
本腳本補這個缺口：卡片徽章（srcb 內容）一律 = 由 album_kinds 推得。

用法：
  python3 bin/sync_card_ytsync.py --check
  python3 bin/sync_card_ytsync.py --apply
"""
import argparse, os, re, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from safe_html import safe_write
import sync_src_badges as SB
import sync_card_more_src as MC

LIB = 'music/library'


def album_kinds(dp):
    p = os.path.join(dp, 'index.html')
    if not os.path.isfile(p):
        return None
    h = open(p, encoding='utf-8', errors='ignore').read()
    ks = set()
    for m in re.finditer(r'<li><a class="row" href="([^"]+)">', h):
        ks.add(SB.src_of(SB.resolve(dp, m.group(1)))[0])
    return ks


def album_site_host(dp):
    """該專輯第一個 site 曲目頁的來源網域（用於全非 YT 時決定徽章）"""
    p = os.path.join(dp, 'index.html')
    h = open(p, encoding='utf-8', errors='ignore').read()
    for m in re.finditer(r'<li><a class="row" href="([^"]+)">', h):
        k, host = SB.src_of(SB.resolve(dp, m.group(1)))
        if k == 'site' and host:
            return host
    return None


def srcb_span(li):
    """回 cfoot 內 srcb 的 (start,end) 或 None"""
    i = li.find('<span class="srcb"')
    if i < 0:
        return None
    d = 0
    for m in re.finditer(r'<(/?)span', li[i:]):
        d += -1 if m.group(1) else 1
        if d == 0:
            return (i, i + m.end())
    return None


def badge_src(rootp, fn, title):
    img = ('<img src="%sassets/%s" alt="%s" title="%s" style="%s">'
           % (rootp, fn, title, title, SB.IMG_STYLE))
    return ('<span class="ytbadge ytimg" title="%s" style="%s">%s</span>'
            % (title, SB.BADGE_STYLE, img))


def fix_card(li, dp, rootp):
    ks = album_kinds(dp)
    if ks is None or not ks:
        return li, None
    has_yt = 'yt' in ks
    has_site = bool(ks - {'yt', 'none'})
    rng = srcb_span(li)
    if not rng:
        return li, None
    cur = li[rng[0]:rng[1]]
    cur_img = re.search(r'assets/((?:badges/)?[a-z0-9-]+\.png)', cur)
    cur_fn = cur_img.group(1) if cur_img else None
    cur_more = 'more-src' in cur
    # 已有徽章圖（assets/ 或 assets/badges/ 皆算）且不是 YT 圖 → 全非 YT 時不動（沿用原徽章）
    if cur_fn and cur_fn != 'yt-logo.png' and not has_yt:
        return li, None
    # 來源占位徽章（ytempty ▶、灰底 svg 來源占位、文字徽章如 GRV）＋全非 YT → 不動（人工暫放占位，不亂蓋）
    if ('ytempty' in cur or '<svg' in cur) and not has_yt and cur_fn is None:
        return li, None
    if not has_yt and cur_fn is None and re.search(r'>[^<>]{1,8}</span>', cur):
        return li, None

    if has_yt and has_site:
        want_fn, want_title, want_more = 'yt-logo.png', 'YouTube', True
    elif has_yt:
        want_fn, want_title, want_more = 'yt-logo.png', 'YouTube', False
    else:
        # 全非 YT → 該網站徽章（沿用原徽章；原徽章若是 yt-logo 才改成 site host 對照）
        host = album_site_host(dp)
        b = SB.badge_for('site', host, None)
        if not b:
            return li, None
        # 圖檔存在才換（避免寫出 assets/xxx.png 不存在的檔）
        if not os.path.isfile(os.path.join(SITE, 'assets', b[0])):
            alt = os.path.join('assets', 'badges', b[0])
            if os.path.isfile(os.path.join(SITE, alt)):
                b = (alt, b[1])
            else:
                return li, None
        want_fn, want_title, want_more = b[0], b[1], False
        if cur_fn == want_fn and not cur_more:
            return li, None

    if cur_fn == want_fn and cur_more == want_more:
        return li, None

    style = SB.BADGE_STYLE
    inner = badge_src(rootp, want_fn, want_title)
    if want_more:
        inner = inner.replace('style="position:static;', 'style="position:relative;', 1)
        mi = re.search(r'(<span class="ytbadge[^>]*><img [^>]*>)', inner)
        if mi:
            inner = inner[:mi.end()] + MC.MORE + inner[mi.end():]
    new_blk = ('<span class="srcb" style="%s">%s</span>' % (SB.SRCB_STYLE, inner))
    new_li = li[:rng[0]] + new_blk + li[rng[1]:]
    return new_li, '%s(more=%s,%s) → %s(more=%s)' % (cur_fn, cur_more, ','.join(sorted(ks)), want_fn, want_more)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    os.chdir(SITE)
    n = 0
    files = 0
    for p in sorted(glob.glob(os.path.join(LIB, '*', 'index.html'))):
        h = open(p, encoding='utf-8').read()
        if 'codechip' not in h:
            continue
        page_dir = os.path.dirname(p)
        rootp = '../' * (os.path.relpath(page_dir, SITE).count(os.sep) + 1)
        out = []; last = 0; hit = 0
        for m in re.finditer(r'<li>(.*?)</li>', h, re.S):
            li = m.group(1)
            hp = re.search(r'<a class="row" href="([^"]+)"', li)
            if not hp or 'class="srcb"' not in li:
                continue
            ap_ = SB.resolve(page_dir, hp.group(1))
            dp = os.path.dirname(ap_)
            new_li, why = fix_card(li, dp, rootp)
            if why:
                hit += 1
                if a.check:
                    print('  ', p, hp.group(1).rstrip('/').split('/')[-1], why)
                out.append(h[last:m.start(1)]); out.append(new_li); last = m.end(1)
        if hit:
            out.append(h[last:])
            nh = ''.join(out)
            files += 1; n += hit
            if a.apply:
                safe_write(p, nh)
    print(('check' if a.check else 'apply'), 'rows', n, 'files', files)


if __name__ == '__main__':
    main()
