#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""音樂圖書館網址簡化（2026-12-18 孝瓏指示）

新網址規則：
  品牌頁  /music/library/<縮寫>                 ex /music/library/05A
  專輯頁  /music/library/<縮寫>/<專輯編號>      ex /music/library/05A/05A-004
  曲目頁  /music/library/<縮寫>/<編號>/<曲名-slug>  ex /music/library/05A/05A-004/toon-tunes-ducks-and-wabbits
  （網址末端不再加 /、不再放作者全名）

用法：
  python3 bin/lib_url_slugs.py --plan     只列計畫（不寫檔）
  python3 bin/lib_url_slugs.py --apply    實際改名＋改連結＋改索引
"""
import os, re, sys, json, shutil, unicodedata, collections, urllib.parse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(BASE, 'music', 'library')
SITE_PREFIX = '/Knowledge-platform.com'

MANUAL_ABBR = {
    '5-alarm': '05A', '5-senses': '05S', '615': '615', '音・辞典': 'ONJ',
    'onetrackaday': 'OTA', 'killer-edge': 'EDGE', 'kpm-ftv-media': 'FTV',
    'killer-tracks': 'KT', 'de-wolfe': 'DWCD', 'image-music-library': 'IMCD',
    'arcadia-cosmos-special-select': 'COS', 'arcadia-cosmos': 'COSMOS',
}
# 全域撞名時的第二順位（人工備援）
ABBR_FIX = {'selectracks-instrumental-catalog': 'STI', 'super-themes': 'STM'}


def norm_code(code: str) -> str:
    """專輯碼 → 網址用：保留字母數字與連字號，大寫。"""
    c = code.strip().upper().replace('_', '-')
    c = re.sub(r'[^0-9A-Z\-]+', '', c)
    c = re.sub(r'-{2,}', '-', c).strip('-')
    return c


def slug(s: str) -> str:
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = s.lower().replace('&', ' and ')
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s or 'x'


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def write(p, s):
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def album_code(ap):
    p = os.path.join(ap, 'index.html')
    if not os.path.exists(p):
        return ''
    m = re.search(r'<div class="albumcode">([^<]*)</div>', read(p))
    return (m.group(1) if m else '').strip()


def build_plan():
    """回傳 list of dict：{brand, brand_abbr, albums:[{dir, code, newcode, tracks:[{dir,title,new}]}]}"""
    brands = sorted(b for b in os.listdir(LIB) if os.path.isdir(os.path.join(LIB, b)))
    raw = {}
    for b in brands:
        bp = os.path.join(LIB, b)
        albs = []
        for a in sorted(os.listdir(bp)):
            ap = os.path.join(bp, a)
            if not os.path.isdir(ap):
                continue
            code = album_code(ap)
            trs = []
            for t in sorted(os.listdir(ap)):
                tp = os.path.join(ap, t)
                if not os.path.isdir(tp) or not os.path.exists(os.path.join(tp, 'index.html')):
                    continue
                s = read(os.path.join(tp, 'index.html'))
                m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
                title = re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else t
                trs.append({'dir': t, 'title': title})
            albs.append({'dir': a, 'code': code, 'tracks': trs})
        raw[b] = albs

    # 品牌縮寫：人工優先，否則用專輯碼字母前綴（眾數）
    abbr = {}
    for b in brands:
        if b in MANUAL_ABBR:
            abbr[b] = MANUAL_ABBR[b]
            continue
        cnt = collections.Counter()
        for al in raw[b]:
            mm = re.match(r'[A-Za-z]+', re.sub(r'[^0-9A-Za-z]', '', al['code'].upper()))
            if mm:
                cnt[mm.group(0)] += 1
        abbr[b] = cnt.most_common(1)[0][0] if cnt else re.sub(r'[^0-9A-Z]', '', b.upper())[:6]
    # 撞名處理
    by = collections.defaultdict(list)
    for b, v in abbr.items():
        by[v].append(b)
    for v, bs in by.items():
        if len(bs) > 1:
            for b in bs:
                if b in ABBR_FIX:
                    abbr[b] = ABBR_FIX[b]
            bs2 = [b for b in bs if b not in ABBR_FIX]
            if len(bs2) > 1:
                for i, b in enumerate(bs2):
                    abbr[b] = (v + chr(ord('B') + i))[:12]
    # 確保唯一
    seen = collections.Counter(abbr.values())
    assert all(v == 1 for v in seen.values()), {k: v for k, v in seen.items() if v > 1}

    plan = []
    for b in brands:
        albs = raw[b]
        # 專輯編號去重
        used = collections.Counter()
        newalbs = []
        for al in albs:
            c = norm_code(al['code'])
            if not c:
                c = re.sub(r'[^0-9A-Z]', '', al['dir'].upper().split('-')[0]) or 'A'
            base = c
            if used[base]:
                k = 2 + used[base]
                c = f'{base}-{k}'
            used[base] += 1
            # 曲目 slug（曲名 only）＋同專輯內去重
            tused = collections.Counter()
            tlist = []
            for tr in al['tracks']:
                sl = slug(tr['title'])
                if tused[sl]:
                    sl = f'{sl}-{2 + tused[sl]}'
                tused[sl] += 1
                tlist.append({'dir': tr['dir'], 'title': tr['title'], 'new': sl})
            newalbs.append({'dir': al['dir'], 'code': c, 'tracks': tlist})
        plan.append({'brand': b, 'abbr': abbr[b], 'albums': newalbs})
    return plan


def find_dups(plan):
    """全域曲名重複：同縮寫不同專輯同名會撞；需在曲目 slug 前綴專輯編號區分"""
    pass


def main():
    apply = '--apply' in sys.argv
    plan = build_plan()
    nb = len(plan)
    na = sum(len(p['albums']) for p in plan)
    nt = sum(len(a['tracks']) for p in plan for a in p['albums'])
    print(f'品牌 {nb}　專輯 {na}　曲目 {nt}')
    for p in plan[:3]:
        print(' ', p['brand'], '→', p['abbr'])
        for a in p['albums'][:2]:
            print('    ', a['dir'], '→', a['code'])
            for t in a['tracks'][:2]:
                print('        ', t['dir'], '→', t['new'])
    json.dump(plan, open('/tmp/lib_slug_plan.json', 'w'), ensure_ascii=False)
    print('計畫已寫 /tmp/lib_slug_plan.json')


if __name__ == '__main__':
    main()
