#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""專輯封面同步器（孝瓏 2027-01-01 22:26：「加個同步器連到網站封面專輯圖片，這樣就不用我放了」）

做什麼
------
掃 music/library/<品牌>/<編號>/index.html 的 herocover 圖，若封面檔不存在（或壞連結），
自動去抓封面存進 assets/covers/，這樣新專輯不必等使用者上傳圖片。

抓圖順序（都失敗才放棄，並印出來）：
  ① 品牌官網封面（孝瓏 2027-01-01 22:33 提供的三個站，畫質最好）
     · Intervox（IVOX）：https://storage.googleapis.com/rsm-intervox-staging/uploads/album/<code>/<code>.jpg
     · Point Music（PML／PCPM）：web-api.pointmusic.com.tw GraphQL searchAlbum → artworkInfo
     · Universal Production Music（UPM）：站台擋爬（Incapsula 403）→ 走 r.jina.ai 代理讀專輯頁 HTML
       （x-respond-with: html），取 dams.cdn.unippm.com/AlbumImages/740x740/<hash>.webp
       專輯網址從本頁或首曲目頁裡的 universalproductionmusic.com/.../albums/<id>/<slug> 找
  ② YouTube：該專輯第一首曲目頁的 ytframe 影片 → maxresdefault 縮圖（16:9，專輯圖置中）
     → 取正中央正方形，存 740x740
  ③ APM Music 官方 CD 圖：https://static.prod.apmmusic.com/images/cd/<SIZE>/<CODE>_<CODE>_<NUM>.jpg
     （只有 115x115 公開；SIZE 試 500x500 → 228x228 → 115x115）
用法
----
  python3 bin/sync_covers.py --check          # 只列出缺封面／壞連結的頁
  python3 bin/sync_covers.py --apply          # 自動補（抓到的存檔、頁面不動）
  python3 bin/sync_covers.py --apply --album KOS/088
"""
import argparse
import glob
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request

ROOT = '/home/jasonlin/clawd/projects/罐頭音樂/網站demo2'
COVERS = os.path.join(ROOT, 'assets/covers')
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/120 Safari/537.36')
HERO_RE = re.compile(r'herocover"[^>]*background-image:url\(\'([^\']+)\'\)')
CODE_RE = re.compile(r'class="albumcode">([^<]+)<')
YT_RE = re.compile(r'data-src="https://www\.youtube\.com/embed/([A-Za-z0-9_-]{11})"')


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Referer': 'https://www.apmmusic.com/'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get('Content-Type', '')


def local_path(url):
    u = url.split('?')[0].replace('https://greensquare5168-debug.github.io', '')
    if u.startswith('/Knowledge-platform.com/'):
        u = u[len('/Knowledge-platform.com/'):]
    return os.path.join(ROOT, u.lstrip('/'))


def apm_candidates(code, num):
    """APM 官方 CD 圖：CODE 例 'KOS-088' → KOS_KOS_0088.jpg"""
    m = re.match(r'([A-Za-z0-9]+)-0*(\d+)$', code.strip())
    if not m:
        return []
    brand, n = m.group(1).upper(), m.group(2)
    outs = []
    for pad in (4, 3):
        nn = n.zfill(pad)
        for size in ('500x500', '228x228', '115x115'):
            outs.append('https://static.prod.apmmusic.com/images/cd/%s/%s_%s_%s.jpg' % (size, brand, brand, nn))
    return list(dict.fromkeys(outs))


def first_yt(page):
    """找該專輯第一首曲目頁的 YouTube 影片 id"""
    s = open(page, encoding='utf-8', errors='ignore').read()
    m = re.search(r'<a class="row" href="([^"]+)"', s)
    if not m:
        return None
    href = m.group(1)
    if href.startswith('/Knowledge-platform.com/'):
        rel = href[len('/Knowledge-platform.com/'):]
    else:
        rel = os.path.normpath(os.path.join(os.path.dirname(page), href)).replace(ROOT + '/', '')
    tp = os.path.join(ROOT, rel.rstrip('/'), 'index.html')
    if not os.path.exists(tp):
        return None
    t = open(tp, encoding='utf-8', errors='ignore').read()
    mm = YT_RE.search(t)
    return mm.group(1) if mm else None


def center_square(img_bytes):
    from PIL import Image
    im = Image.open(io.BytesIO(img_bytes)).convert('RGB')
    w, h = im.size
    side = min(w, h)
    im = im.crop(((w - side) // 2, (h - side) // 2, (w - side) // 2 + side, (h - side) // 2 + side))
    if side != 740:
        im = im.resize((740, 740), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=92)
    return buf.getvalue()


POINT_GRAPHQL = 'https://web-api.pointmusic.com.tw/graphql'
POINT_Q = ('query searchAlbum($in: SearchAlbumWithPaginationInput!) { searchAlbum(in: $in) '
           '{ data { albumCode albumTitleDisplay albumUid artworkInfo } } }')
POINT_BRANDS = ('PML', 'PCPM', 'POINT', 'PT')


def fetch_bytes(url, data=None, headers=None, timeout=25, ua=True):
    h = {'User-Agent': UA} if ua else {}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get('Content-Type', '')


def brand_site_cover(rel, code, page=None):
    """品牌官網封面（Intervox／Point／UPM）→ (bytes, 說明) 或 (None, 說明)"""
    brand = rel.split('/')[2] if rel.count('/') >= 3 else ''
    nums = re.sub(r'[^0-9A-Za-z]', '', code)          # IVOX-051 → IVOX051
    # ① Intervox
    if brand.upper() == 'IVOX' or code.upper().startswith('IVOX'):
        k = nums.lower()                              # ivox051
        for suffix in ('.jpg', '.png'):
            u = 'https://storage.googleapis.com/rsm-intervox-staging/uploads/album/%s/%s%s' % (k, k, suffix)
            try:
                data, _ = fetch_bytes(u)
            except Exception:
                continue
            if data[:2] == b'\xff\xd8' or data[:4] == b'\x89PNG':
                return data, 'Intervox 官網原圖（%d KB）' % (len(data) // 1024)
        return None, 'Intervox 官網無此封面'
    # ③ Universal Production Music（多品牌都用 UPM：Atmosphere 等）→ 看頁面有沒有 UPM 專輯連結
    if page:
        data, note = upm_cover(page, rel)
        if data:
            return data, note
    # ② Point Music
    if brand.upper() in POINT_BRANDS or code.upper().startswith(POINT_BRANDS):
        body = json.dumps({'query': POINT_Q, 'variables': {'in': {
            'keyword': nums, 'includeTags': [], 'excludeTags': [], 'includeTagGroups': [],
            'excludeTagGroups': [], 'includeLabels': [], 'excludeLabels': [],
            'paginationInfo': {'currentPage': 1, 'pageSize': 10}, 'accountUid': ''}}}).encode()
        try:
            raw, _ = fetch_bytes(POINT_GRAPHQL, data=body, headers={
                'Content-Type': 'application/json', 'Origin': 'https://www.pointmusic.com.tw',
                'Referer': 'https://www.pointmusic.com.tw/'})
            d = json.loads(raw)
            for a in (d.get('data', {}).get('searchAlbum', {}).get('data') or []):
                if re.sub(r'[^0-9A-Za-z]', '', a.get('albumCode', '')).upper() == nums.upper():
                    art = a.get('artworkInfo') or ''
                    if art:
                        u = art if art.startswith('http') else 'https://storage.googleapis.com/' + art.lstrip('/')
                        data, _ = fetch_bytes(u)
                        if data[:2] == b'\xff\xd8' or data[:4] == b'\x89PNG':
                            return data, 'Point Music 官網原圖（%d KB）' % (len(data) // 1024)
        except Exception as e:
            return None, 'Point 官網查詢失敗：%s' % type(e).__name__
        return None, 'Point 官網查無此專輯'
    return None, ''


UPM_URL_RE = re.compile(r'(?:https?://)?(?:www\.)?universalproductionmusic\.com/[a-z-]+/discover/albums/\d+/[A-Za-z0-9-]+')


def upm_album_url(page, rel):
    """找這張專輯的 UPM 頁面網址（本頁或首曲目頁裡的連結）"""
    s = open(page, encoding='utf-8', errors='ignore').read()
    m = UPM_URL_RE.search(s)
    if m:
        return 'https://' + m.group(0).replace('https://', '')
    # 首曲目頁
    mm = re.search(r'<a class="row" href="([^"]+)"', s)
    if mm:
        href = mm.group(1)
        relp = (href[len('/Knowledge-platform.com/'):] if href.startswith('/Knowledge-platform.com/')
                else os.path.relpath(os.path.join(os.path.dirname(page), href + '/index.html'), ROOT))
        tp = os.path.join(ROOT, relp.rstrip('/'), 'index.html')
        if os.path.exists(tp):
            t = open(tp, encoding='utf-8', errors='ignore').read()
            u = UPM_URL_RE.search(t)
            if u:
                return 'https://' + u.group(0).replace('https://', '')
    return None


def upm_cover(page, rel):
    url = upm_album_url(page, rel)
    if not url:
        return None, ''
    try:
        # 註：r.jina.ai 會擋自訂 User-Agent（403）→ 這裡不帶 UA 才過
        raw, _ = fetch_bytes('https://r.jina.ai/' + url.split('#')[0], headers={'x-respond-with': 'html'},
                             timeout=90, ua=False)
        html = raw.decode('utf-8', 'ignore')
        m = re.search(r'AlbumImages/740x740/([^"\'()\s]+)', html) or re.search(r'AlbumImages/370x370/([^"\'()\s]+)', html)
        if not m:
            return None, 'UPM 頁面找不到封面'
        cu = 'https://dams.cdn.unippm.com/AlbumImages/740x740/' + m.group(1)
        data, _ = fetch_bytes(cu, timeout=40)
        if data[:4] == b'RIFF' or data[:4] == b'\x89PNG' or data[:2] == b'\xff\xd8':
            try:
                from PIL import Image
                im = Image.open(io.BytesIO(data)).convert('RGB')
                buf = io.BytesIO(); im.save(buf, 'JPEG', quality=92); data = buf.getvalue()
            except Exception:
                pass
            return data, 'UPM 官網原圖（%d KB）' % (len(data) // 1024)
    except Exception as e:
        return None, 'UPM 抓取失敗：%s' % type(e).__name__
    return None, ''


def grab(page, code, num, rel=''):
    """回傳 (bytes, 來源說明) 或 (None, 原因)"""
    notes = []
    # ⓪ 品牌官網原圖（畫質最好）
    data, note = brand_site_cover(rel, code, page)
    if data:
        return data, note
    if note:
        notes.append(note)
    # ① YouTube maxres（1280x720 → 中央 720 正方形，畫質比 APM 115 好）
    vid = first_yt(page)
    if vid:
        try:
            data, ct = fetch('https://i.ytimg.com/vi/%s/maxresdefault.jpg' % vid)
            if data[:2] == b'\xff\xd8':
                return center_square(data), 'YouTube maxres（中央正方形 720→740）'
        except Exception as e:
            notes.append('yt %s' % type(e).__name__)
    # ② APM Music 官方 CD 圖（只有 115x115 公開，畫質較低但一定是官方原圖）
    for u in apm_candidates(code, num):
        try:
            data, ct = fetch(u)
        except Exception as e:
            notes.append('apm %s' % type(e).__name__)
            continue
        if data[:2] == b'\xff\xd8' or data[:4] == b'\x89PNG':
            return data, 'apmmusic ' + u.split('/')[-3]
    return None, '; '.join(notes[-3:]) or '無來源'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--album', default='')
    ap.add_argument('--localize', action='store_true', help='遠端圖也抓回本機（預設不動，維持熱鏈）')
    a = ap.parse_args()

    pages = sorted(glob.glob(os.path.join(ROOT, 'music/library/*/*/index.html')))
    miss = []
    for p in pages:
        rel = p.replace(ROOT + '/', '')
        if a.album and a.album not in rel:
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        m = HERO_RE.search(s)
        if not m:
            continue
        url = m.group(1)
        if url.startswith('http') and 'greensquare5168' not in url:
            if a.localize:
                miss.append((rel, url, 'remote'))
            continue
        lp = local_path(url)
        if not os.path.exists(lp):
            miss.append((rel, url, 'missing'))
    print('缺封面：%d 頁（--localize 才會含遠端圖）' % len(miss))
    fixed = 0
    for rel, url, kind in miss:
        s = open(os.path.join(ROOT, rel), encoding='utf-8', errors='ignore').read()
        cm = CODE_RE.search(s) or re.search(r'<title>([^<]+?)｜', s)
        code = cm.group(1).strip() if cm else ''
        num = rel.split('/')[-2]
        if not a.apply:
            print('  %-12s %s  [%s]' % (kind, rel, code))
            continue
        data, src = grab(os.path.join(ROOT, rel), code, num, rel)
        if not data:
            print('  ✗ %s（%s）%s' % (rel, code, src))
            continue
        lp = local_path(url)
        os.makedirs(os.path.dirname(lp), exist_ok=True)
        open(lp, 'wb').write(data)
        fixed += 1
        print('  ✓ %s ← %s（%d KB）' % (rel, src, len(data) // 1024))
    if a.apply:
        print('已補封面：%d 張' % fixed)


if __name__ == '__main__':
    main()
