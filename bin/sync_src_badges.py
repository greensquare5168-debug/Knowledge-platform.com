#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""專輯列來源徽章 ← 曲目頁「來源視窗」自動同步（孝瓏 2026-12-15 規則）

規則：專輯頁每一列的徽章 = 該列連結的曲目頁裡面「視窗連結」的來源
  - 曲目頁嵌 YouTube（iframe youtube.com/embed）→ assets/yt-logo.png（YouTube 徽章）
  - 曲目頁嵌官網視窗（class="srcframe" + srccap 來源網站：<host>）→ 該來源的徽章
  - 兩者都沒有（舊頁面沒視窗）→ 不動（保持原樣）

來源 → 徽章圖對照（只用站上已有圖檔；沒有對應圖的來源 → 用 jw.png 等品牌圖）
用法：
  python3 bin/sync_src_badges.py --check      # 只檢查，印出不一致清單
  python3 bin/sync_src_badges.py --apply      # 修正（走 safe_html）
"""
import argparse, os, re, sys
from collections import Counter
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

LIB = '罐頭音樂研究所/圖書館音樂'

SRCB_STYLE = ('position:relative;display:inline-flex;align-items:center;justify-content:center;'
              'width:43px;height:24px;flex:0 0 43px;margin-left:6px;margin-right:10px')
BADGE_STYLE = ('position:static;margin:0;padding:0;background:none;border-radius:0;box-shadow:none;'
               'min-width:0;display:flex;align-items:center;justify-content:center;line-height:0')
IMG_STYLE = 'display:block;max-width:26px;max-height:22px;width:auto;height:auto'

# host（子網域）→ (徽章圖檔, alt/title 文字)
HOST_BADGE = [
    ('dl.music-yamato.jp', 'brand-dl-note.png', 'DL-music 官網'),
    ('euromusicro.eu', 'eum-euro.png', 'Euromusic background music system'),
    ('warnerchappellpm.com', 'wc-monogram.png', 'Warner Chappell Production Music'),
    ('universalproductionmusic.com', 'upm-mark.png', 'Universal Production Music'),
    ('ncslibrary.nichion.co.jp', 'ncs-logo.png', 'Nichion Creative Sounds'),
    ('reliable-source.co.uk', 'rsm-logo.png', 'Reliable Source Music'),
    ('musicforproductions.com', 'mfp-logo.png', 'Music for Productions'),
    ('apmmusic.com', 'apm-logo.png', 'APM Music'),
    ('cssmusic.com', 'sourceaudio.png', 'SourceAudio'),
    ('extrememusic.com', 'xtr-logo.png', 'Extreme Music'),
    ('upright-music.dk', 'upr-logo.png', 'Upright Music'),
    ('flippermusic.it', 'flp-mark.png', 'Flippermusic'),
    ('mediatracks.co.uk', 'mtr-logo.png', 'Media Tracks'),
    ('thedinermusic.com', 'the-diner.png', 'The Diner Music'),
    ('videohelper.com', 'vh-logo.png', 'VideoHelper'),
    ('hifive.sourceaudio.com', '5sm-badge.png', '5 Alarm Music'),
    ('primalhousemusic.com', 'phm-logo.png', 'Primal House Music'),
    ('slipstream.sourceaudio.com', 'slipstream-mark.png', 'Slipstream'),
    ('sourceaudio.com', 'sourceaudio.png', 'SourceAudio'),
    ('groove-musicsearch.com', 'brands/groovers.png', 'Groovers Music Library'),
    ('jwmediamusic.com', 'jw.png', 'JW Media Music'),
    ('standardmusiclibrary.com', 'standard.png', 'Standard Music Library'),
    ('soundiva', 'soundiva.png', 'Soundiva'),
    ('scorehelper', 'scorehelper.png', 'ScoreHelper'),
    ('sonoton', 'sonoton.png', 'Sonoton'),
    ('point', 'point.png', 'Point Music'),
    ('megatrax', 'megatrax.png', 'Megatrax'),
    ('mastersource', 'mastersource.png', 'Master Source'),
    ('groove-musicsearch.com', 'grv-logo.png', 'Groove Music Library'),
]
# 沒有專屬徽章圖、但頁面品牌有品牌圖的（依資料夾 publisher 名稱）
PUB_BADGE = {
    'bigin': ('bigin-badge.png', 'BIGIN Music'),
    'deneb-records': ('echo-logo.png', 'Echo Music Library'),
    'primrose': ('echo-logo.png', 'Echo Music Library'),
    'jw': ('jw.png', 'JW Media Music'),
    'standard': ('standard.png', 'Standard Music Library'),
    'megatrax': ('megatrax.png', 'Megatrax'),
    'scorehelper': ('scorehelper.png', 'ScoreHelper'),
    'soundiva': ('soundiva.png', 'Soundiva'),
    'sonoton': ('sonoton.png', 'Sonoton'),
    'point': ('point.png', 'Point Music'),
    'mastersource': ('mastersource.png', 'Master Source'),
}


def resolve(dp, href):
    d = unquote(href.split('?')[0].split('#')[0]).rstrip('/')
    if d.startswith('/music-library/'):
        d = d[len('/music-library/'):]
    elif d.startswith('/'):
        d = d.lstrip('/')
    if not d.startswith('罐頭音樂研究所'):
        d = os.path.normpath(os.path.join(dp, d))
    d = os.path.normpath(d)
    return d if d.endswith('.html') else os.path.join(d, 'index.html')


def src_of(p):
    """回傳 ('yt', None) / ('site', host) / ('none', None)"""
    try:
        s = open(p, encoding='utf-8', errors='ignore').read()
    except Exception:
        return ('none', None)
    if 'youtube.com/embed' in s:
        return ('yt', None)
    m = re.search(r'<div class="srccap">來源網站：([^ <（]+)', s)
    if m:
        return ('site', m.group(1).strip())
    m = re.search(r'<div class="srcframe"[^>]*><iframe[^>]*src="https?://([^/"]+)', s)
    if m:
        return ('site', m.group(1))
    return ('none', None)


def badge_for(kind, host, pub):
    if kind == 'yt':
        return ('yt-logo.png', 'YouTube')
    if kind != 'site':
        return None
    h = (host or '').lower()
    for key, fn, title in HOST_BADGE:
        if key in h:
            return (fn, title)
    return PUB_BADGE.get(pub)


def badge_html(rootp, fn, title):
    src = '%sassets/%s' % (rootp, fn)
    img = ('<img src="%s" alt="%s" title="%s" style="%s">' % (src, title, title, IMG_STYLE))
    return ('<span class="ytbadge ytimg" title="%s" style="%s">%s</span>'
            % (title, BADGE_STYLE, img))


def current_badge(inner):
    m = re.search(r'<span class="srcb"[^>]*>([\s\S]*?)</span>\s*(?=<span class="go"|</a>)', inner)
    if not m:
        return None, m
    blk = m.group(1)
    im = re.search(r'<img[^>]*src="([^"]+)"', blk)
    if im:
        return os.path.basename(im.group(1).split('?')[0]), m
    if 'ytempty' in blk or '▶' in blk:
        return 'EMPTY', m
    if '<svg' in blk:
        return 'ARROW', m
    return 'OTHER', m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--show', default='')
    a = ap.parse_args()
    os.chdir(SITE)
    total = Counter()
    fixes = []
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        if a.show and a.show not in dp:
            continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if 'class="albumlist"' not in h:
            continue
        pub = os.path.relpath(dp, LIB).split(os.sep)[0]
        rootp = '../' * len(os.path.relpath(dp, SITE).split(os.sep))
        changed = [0]

        def rep(m):
            href, inner = m.group(1), m.group(2)
            tp = resolve(dp, href)
            if not os.path.isfile(tp):
                total['missing_page'] += 1
                return m.group(0)
            kind, host = src_of(tp)
            want = badge_for(kind, host, pub)
            if not want:
                total['no_rule'] += 1
                return m.group(0)
            cur, mm = current_badge(inner)
            if cur == want[0]:
                total['ok'] += 1
                return m.group(0)
            total['fix'] += 1
            new_blk = '<span class="srcb" style="%s">%s</span>' % (SRCB_STYLE, badge_html(rootp, *want))
            if mm:
                inner = inner[:mm.start()] + new_blk + inner[mm.end():]
            else:
                mo = re.search(r'<span class="go"[^>]*>', inner)
                if mo:
                    inner = inner[:mo.start()] + new_blk + inner[mo.start():]
                else:
                    return m.group(0)
            fixes.append((p, os.path.basename(dp) + '/' + href.rstrip('/').split('/')[-1], cur, want[0]))
            changed[0] += 1
            return '<li><a class="row" href="%s">%s</a></li>' % (href, inner)

        h2 = re.sub(r'<li><a class="row" href="([^"]+)">(.*?)</a></li>', rep, h, flags=re.S)
        if changed[0] and a.apply:
            if safe_write:
                safe_write(p, h2)
            else:
                open(p, 'w', encoding='utf-8').write(h2)
    print(dict(total))
    if a.check:
        for f in fixes[:80]:
            print('  ', f[0].replace(LIB + '/', ''), '|', f[1], '|', f[2], '→', f[3])
        if len(fixes) > 80:
            print('  ... 共', len(fixes), '列')


if __name__ == '__main__':
    main()
