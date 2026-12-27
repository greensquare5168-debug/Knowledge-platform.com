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

LIB = 'music/library'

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
    ('masterclass.sourceaudio.com', 'mc-mark.png', 'Music Masterclass'),
    ('cssmusic.com', 'sourceaudio.png', 'SourceAudio'),
    ('echomusicpg.com', 'echo-logo.png', 'Echo Music Library'),
    ('bucksproductionmusic.com', 'standard.png', 'Standard Music Library'),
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
    ('groove-musicsearch.com', 'groovers.png', 'Groovers Music Library'),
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
PUB_ALIAS = {
    'kpm': ('kpm.png', 'KPM'),
    'parry': ('parry.png', 'Parry Music'),
    'atmosphere': ('atmosphere.png', 'Atmosphere Music'),
    'selected-sound': ('selected-sound.png', 'Selected Sound'),
    'blue-dot': ('blue-dot.png', 'Blue Dot Music'),
    'sound-ideas': ('sound-ideas.png', 'Sound Ideas'),
    'cpm': ('cpm.png', 'CPM Music'),
    'fontana': ('fontana.png', 'Fontana Music'),
    'x-series': ('x-series.png', 'X-Series'),
    'mastersource': ('mastersource.png', 'Master Source'),
    'hibou': ('hibou.png', 'Hibou Music'),
    'bruton': ('bruton.png', 'Bruton Music'),
}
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
    if d.startswith('/Knowledge-platform.com/'):
        d = d[len('/Knowledge-platform.com/'):]
    elif d.startswith('/'):
        d = d.lstrip('/')
    if not d.startswith('music'):
        d = os.path.normpath(os.path.join(dp, d))
    d = os.path.normpath(d)
    return d if d.endswith('.html') else os.path.join(d, 'index.html')


def _frame_url(s):
    """抓曲目頁「視窗」實際載入的網址（順序＝頁面真實呈現優先）

    2026-12-22 孝瓏：「徽章種類要跟曲目頁的網址同步，是 yt 窗口的就顯示 yt 徽章，
    記住是看來源網站不是品牌」
    → 頁面改成 data-src 延遲載入（frame.js 在瀏覽器補 iframe），
      所以 data-src 才是真正的視窗網址；只看文字裡的 youtube.com/embed 會全誤判。
    回傳 (class, url)：class ∈ {'ytframe','srcframe',None}
    """
    for cls in ('ytframe', 'srcframe'):
        m = re.search(r'<div class="%s"[^>]*data-src="([^"]+)"' % cls, s)
        if m:
            return (cls, m.group(1))
        m = re.search(r'<div class="%s"[^>]*>\s*<iframe[^>]*src="([^"]+)"' % cls, s)
        if m:
            return (cls, m.group(1))
    m = re.search(r'<iframe[^>]*src="(https?://[^"]+)"', s)
    if m:
        return (None, m.group(1))
    return (None, '')


def src_of(p):
    """回傳 ('yt', None) / ('site', host) / ('none', None)

    2026-12-15 孝瓏：「只要曲目頁網址是那個網站就顯示」
    2026-12-22 孝瓏：「是 yt 窗口的就顯示 yt 徽章，記住是看來源網站不是品牌」
    → 兩種視窗：class=ytframe ＝ YouTube 視窗（YouTube 徽章）；
      class=srcframe ＝ 來源網站視窗（依視窗網域給該站徽章）。
      不看品牌、不看曲目頁資料夾。
    """
    try:
        s = open(p, encoding='utf-8', errors='ignore').read()
    except Exception:
        return ('none', None)
    cls, url = _frame_url(s)
    if cls == 'ytframe':
        # YT 視窗（data-src 指向 youtube 或舊頁 ytframe 內寫死的外站）→ 一律 YT 徽章
        return ('yt', None)
    if cls == 'srcframe':
        h = re.sub(r'^https?://', '', url).split('/')[0].lower()
        if 'youtube' in h:
            return ('yt', None)
        if h:
            return ('site', h)
    if cls is None and url:
        h = re.sub(r'^https?://', '', url).split('/')[0].lower()
        return ('yt', None) if 'youtube' in h else ('site', h)
    if 'youtube.com/embed' in s:
        return ('yt', None)
    m = re.search(r'<div class="srccap">來源網站：([^ <（]+)', s)
    if m:
        name = m.group(1).strip()
        if '.' in name:          # 是網域
            return ('site', name)
        # 來源名稱不是網域（例 "Music Masterclass"）→ 取旁邊 winlink 的網域
        w = re.search(r'winlink" href="https?://([^/"]+)', s)
        if w:
            return ('site', w.group(1))
        return ('site', name)
    m = re.search(r'<div class="srcframe"[^>]*><iframe[^>]*src="https?://([^/"]+)', s)
    if m:
        return ('site', m.group(1))
    # 曲目頁有 <div class="ytframe"> → 就是 YouTube 影片（孝瓏 2026-12-15：「kpm 我記得是 YT」）
    # ⚠️ 舊頁的 ytframe 仍寫死 apmmusic.com 的 iframe src，但站上就是當 YouTube 播放器用 → 一律 YT 徽章
    if 'class="ytframe"' in s:
        return ('yt', None)
    for mm in re.finditer(r'<iframe[^>]*src="https?://([^/"]+)', s):
        h = mm.group(1).lower()
        return ('yt', None) if 'youtube' in h else ('site', h)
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
        if kind == 'none':
            # 2026-12-22 孝瓏：「我說過很多次了，yt 就是曲目頁視窗」
            # 曲目頁沒有 srcframe（官網視窗）→ 就是 yt 視窗（沒抓到嵌入的頁）→ 一律 YT 徽章
            # （廢除 2026-12-15「沒視窗就放品牌圖」→ 品牌圖不是來源網站徽章）
            return ('yt-logo.png', 'YouTube')
        return None
    h = (host or '').lower()
    if h.startswith('www.'):
        h = h[4:]
    for key, fn, title in HOST_BADGE:
        if key in h:
            return (fn, title)
    return PUB_BADGE.get(pub)


# 2026-12-22 16:00 孝瓏：「其他徽章錯了，應該用 yt 徽章，這是 dl-music 的徽章」
# → 廢除「專輯內有非 YT 就把該專輯 YT 列蓋成 ytdots」規則（ytdots.png 是 dl-music 的牌圖，不是通用 YT 徽章）
#   yt 列一律用 yt-logo.png；官網列照 HOST_BADGE 各自徽章。
def badge_html(rootp, fn, title):
    src = '%sassets/%s' % (rootp, fn)
    img = ('<img src="%s" alt="%s" title="%s" style="%s">' % (src, title, title, IMG_STYLE))
    return ('<span class="ytbadge ytimg" title="%s" style="%s">%s</span>'
            % (title, BADGE_STYLE, img))


def current_badge(inner):
    # 2026-12-27：舊列（BVA/001）srcb 後面沒有 › 按鈕 → 舊 regex（需 (?=<span class="go"|</a>)）
    #   抓不到、current_badge 回 None → 每次都被當要修 → apply 無限循環（fix 30 永遠修不完）。
    #   改成「srcb 起、平衡括號掃到它的 </span>」直接切出整個 block。
    m = re.search(r'<span class="srcb"[^>]*>', inner)
    if not m:
        return None, None
    i = m.end(); depth = 1; j = i
    while j < len(inner) and depth:
        o = inner.find('<span', j); c = inner.find('</span>', j)
        if c < 0:
            break
        if o >= 0 and o < c:
            depth += 1; j = o + 5
        else:
            depth -= 1; j = c + 7
    blk = inner[i:j]
    mm = re.match(r'[\s\S]*?</span>', inner[m.start():j])
    span_end = m.start() + len(mm.group(0)) if mm else j
    sm = type('M', (), {'start': lambda s_: m.start(), 'end': lambda s_: span_end})()
    im = re.search(r'<img[^>]*src="([^"]+)"', blk)
    if im:
        return os.path.basename(im.group(1).split('?')[0]), sm
    if 'ytempty' in blk or '▶' in blk:
        return 'EMPTY', sm
    if '<svg' in blk:
        return 'ARROW', sm
    return 'OTHER', sm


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
                    # 2026-12-27：整列沒有 srcb 也沒有 › 按鈕（BVA/001 一類舊列只有 rn + mark）
                    #   → 插在 mark 之後；再退一步插在 </span> 收尾前
                    mk = re.search(r'<span class="mark[^>]*>.*?</span>', inner, re.S)
                    if mk:
                        inner = inner[:mk.end()] + new_blk + inner[mk.end():]
                    else:
                        inner = inner + new_blk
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
