#!/usr/bin/env python3
"""曲目頁「使用作品」自動同步排序器（孝瓏 2026-12-11 要求）

排序規則（2026-12-11 孝瓏定案：「先依品牌，再依集數，同節目要相鄰」）：
  1. **第一層：品牌**（YOYO/巧連智/公視/momo/古古食…）→ 依「使用公司」清單裡的品牌次序
  2. **第二層：節目**（童話世界、嘻遊記、狗狗週記、料理甜甜圈…）→ 同品牌內依網站節目次序；**同節目的集數必須相鄰**
  3. **第三層：集數／季／週次**（第02集 < 第21集；第1季 < 第2季）→ 數字自然排序
  4. 找不到對應的（外部連結、不在網站清單的作品）→ 排最後，彼此維持原相對次序
  5. 只搬「使用作品」的 <li>；來源連結（srccap/srcframe/ytframe）與空行（blankline）留在原位置

用法（在 網站demo2/music 下）：
  python3 ../../bin/sync_usage_order.py            # 預覽（dry-run）
  python3 ../../bin/sync_usage_order.py --apply    # 實際寫入（走 safe_html）
  python3 ../../bin/sync_usage_order.py --apply --from library/cpm   # 只掃某子目錄
  python3 ../../bin/sync_usage_order.py --report   # 只統計：幾頁需要重排
"""
import re, os, sys, glob, json, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

APPLY = '--apply' in sys.argv
REPORT = '--report' in sys.argv
SUB = None
if '--from' in sys.argv:
    SUB = sys.argv[sys.argv.index('--from') + 1]

BASE = os.path.join(os.getcwd(), 'music') if os.path.basename(os.getcwd()) != 'music' else os.getcwd()  # music
RANK_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'usage_order_rank.json')


def norm(base, href):
    href = href.split('#')[0].split('?')[0]
    # 2026-12-19 修：yoyotv（等站內重整過的頁）連結變成「完整網址」
    #   https://greensquare5168-debug.github.io/Knowledge-platform.com/music/company/...
    #   → 舊寫法當外連丟掉 → build_rank 走不進 yoyotv 分支（RANK 只有 1 筆）
    #   → Funky Dude 等 YOYO 作品的排序全掉到 unknown
    if href.startswith('http'):
        m = re.match(r'https?://[^/]+(/Knowledge-platform\.com/.*)$', href)
        if not m:
            return None
        href = m.group(1)
    if href.startswith('/Knowledge-platform.com/'):
        p = href[len('/Knowledge-platform.com/'):]
    elif href.startswith('/'):
        return None
    else:
        p = os.path.join(os.path.dirname(base), href)
    p = os.path.normpath(urllib.parse.unquote(p).replace('\\', '/'))
    if not p.endswith('.html'):
        p = os.path.join(p, 'index.html')
    return p


def build_rank():
    """DFS 使用公司/index.html 的 a.row 清單 → 作品頁 → 排序號"""
    rank, n = {}, [0]
    site = os.path.normpath(os.path.join(BASE, '..'))
    os.chdir(site)
    roots = ['music/company/index.html', 'index.html']

    def walk(rel, d=0):
        if rel in rank or d > 12 or not os.path.exists(rel):
            return
        rank[rel] = n[0]
        n[0] += 1
        try:
            h = open(rel, encoding='utf-8', errors='ignore').read()
        except Exception:
            return
        for href in re.findall(r'<a class="row" href="([^"]+)"', h):
            t = norm(rel, href)
            if t:
                walk(t, d + 1)

    for r in roots:
        if os.path.exists(r):
            walk(r)
    return rank


RANK = build_rank()


def _rel_path(href, page=None):
    """任何形式的 href（絕對 /Knowledge-platform.com/… 或相對 ../）→ 站根相對路徑"""
    path = href.split('#')[0].split('?')[0]
    if path.startswith('mailto:'):
        return None
    if path.startswith('http'):
        # 2026-12-19：站內完整網址（yoyotv 等頁用 https://…github.io/Knowledge-platform.com/…）→ 轉站內路徑
        m = re.match(r'https?://[^/]+(/Knowledge-platform\.com/.*)$', path)
        if not m:
            return None
        path = m.group(1)
    if path.startswith('/Knowledge-platform.com/'):
        # 絕對站台路徑：直接對站根（不依頁面位置）
        p = urllib.parse.unquote(path[len('/Knowledge-platform.com/'):])
    elif path.startswith('/'):
        return None
    else:
        base_rel = os.path.dirname(os.path.relpath(page, os.getcwd())) if page else ''
        p = os.path.normpath(os.path.join(base_rel, urllib.parse.unquote(path)))
    p = p.replace('\\', '/')
    if not p.endswith('.html'):
        p = os.path.join(p, 'index.html')
    return os.path.normpath(p)


def tolocal(href, page=None):
    """作品頁連結 → 站根相對路徑（含 music/ 前綴，與 build_rank 的 key 對齊）"""
    q = _rel_path(href, page)
    if q is None:
        return None
    return q if (q.startswith('music/') or os.path.exists(q)) else os.path.join('music', q)


def _old_tolocal(href):
    if not href.startswith('/Knowledge-platform.com/'):
        return None
    q = urllib.parse.unquote(href.split('#')[0][len('/Knowledge-platform.com/'):])
    if not q.endswith('.html'):
        q = os.path.join(q, 'index.html')
    q = os.path.normpath(q)
    # build_rank 的 key 是「站根相對（含 music/）」；/Knowledge-platform.com/ 省略了這一層
    return q if (q.startswith('music/') or os.path.exists(q)) else os.path.join('music', q)


CURPAGE = [None]

# 品牌內的「節目」優先次序（孝瓏 2026-12-11：點點名 → 大頭小狀元 → 童話世界 …）
SHOW_ORDER = {
    # 孝瓏 2026-12-11 17:07 指定：YOYO 依 yoyotv 頁排法（點點名、大頭小狀元、嘻遊記、童話世界、料理甜甜圈…）
    # yoyo小狀元是大頭小狀元的集數 → 直接併入大頭小狀元（同節目相鄰）
    # 2026-12-15 孝瓏（Puppy Puppy 曲目頁）：順序應是 大頭小狀元 → 健康即時通 → 料理甜甜圈
    #   → 依 yoyotv 節目頁實際排法（yoyotv/index.html 的 a 連結次序）重排
    # 2026-12-19 孝瓏：節目目錄英文化（健康即時通→Health-Instant-Messenger、yoyo嘻遊記→YOYO-Fun-Travelogue 等）
    # 2026-12-19 孝瓏（Naughty Alice 曲目頁）：YOYO小狀元 是獨立節目（YOYO-Little-Champion 目錄），
    #   要排在 童話世界 前面 → 照 YOYOTV/index.html a.row 實際次序更新（黑蕉→YOYO FUN→大頭→小狀元→健康…）
    # 2026-12-19 孝瓏（Naughty Alice 第三版，20:00）：YOYO小狀元 要在 童話世界 前面
    #   → 回到小狀元在 YOYO-World-of-Fairy-Tale 之前（19:51 那版改錯方向）
    'YOYOTV': ['YOYO-Roll-Call', 'Super-Talent-Show', 'Black-Banana-Fun-Easy', 'YOYO-Fun-Easy', 'Bighead-Little-Champion',
               'YOYO-Little-Champion', 'Health-Instant-Messenger', 'YOYO-Fun-Travelogue', 'YOYO-World-of-Fairy-Tale',
               'Cuisine-Donut', 'YOYOMAN-Theater', 'A-Di-Gu-Visitor-Chronicles', 'Scientific-Detective-Regiment',
               'Fun-Nature', 'Origins-of-Food', 'Just-Wanna-Play', 'SOS&M-Big-Band', 'Origins-of-Haka'],
    # 2026-12-15 孝瓏（Twilight Waltz 曲目頁）：巧連智使用公司裡的次序要照
    #   巧連智/index.html 的實際 a.row 次序（abc-bubbles → 寶寶版 → 幼幼版 → 快樂版 → 成長版 → 學習版 → 低年級版 → 中年級版 → 奇酷網）
    #   ⚠ 2026-12-15 教訓（同 yoyotv）：這張手寫表只是 fallback；主排序是 build_rank() 實走使用公司的 RANK。
    'Benesse': ['abc-bubbles', '寶寶版', '幼幼版', '快樂版', '成長版', '學習版', '低年級版', '中年級版', 'Benesse奇酷網', '巧連智奇酷網'],
    '巧連智': ['abc-bubbles', '寶寶版', '幼幼版', '快樂版', '成長版', '學習版', '低年級版', '中年級版', '巧連智奇酷網'],
}
# 節目別名 → 併入同一個節目（排序時視為同一節目）
SHOW_MERGE = {
    'yoyo小狀元': '大頭小狀元',
}

# 品牌（＝使用公司清單第一層）→ 次序
BRANDS = ['PTS', 'YOYOTV', 'Momokids', 'Benesse', 'Good-Good-Food']  # 預設值；實際由 _load_brands() 從使用公司頁覆寫
# 2026-12-19 公司目錄改英文名：公視→PTS momo親子台→Momokids 巧連智→Benesse 古古食→Good-Good-Food
BRAND_RANK = {b: i for i, b in enumerate(BRANDS)}


def _load_brands():
    """從『使用公司/index.html』的 a.row 讀品牌次序（與網站排法完全一致）"""
    global BRANDS, BRAND_RANK
    f = os.path.join(BASE, '..', '使用公司', 'index.html')
    if not os.path.exists(f):
        return
    h = open(f, encoding='utf-8', errors='ignore').read()
    got = []
    for href in re.findall(r'<a class="row" href="([^"]+)"', h):
        seg = [s for s in urllib.parse.unquote(href).split('/') if s]
        if seg:
            got.append(seg[-1])
    if got:
        BRANDS = got
        BRAND_RANK = {b: i for i, b in enumerate(BRANDS)}


_load_brands()
# 品牌顯示名（給「使用作品」列的標題文字比對用）
BRAND_ALIAS = {
    'YOYOTV': ['YOYO點點名', 'YOYO童話世界', 'YOYO嘻遊記', 'YOYO小狀元', 'YOYO',
               '狗狗週記', '料理甜甜圈'],
    'PTS': ['公視'], 'Momokids': ['momo', 'MOMO親子台'], 'Benesse': ['巧連智'],
    'Good-Good-Food': ['古古食'],
    # 舊名保留（保險）
    '公視': ['公視'], 'momo親子台': ['momo'], '巧連智': ['巧連智'], '古古食': ['古古食'],
}


def _brand_of(path):
    if not path:
        return None
    parts = path.split('/')
    if 'music' in parts:
        i = parts.index('music')
        if len(parts) > i + 1:
            return parts[i + 1]
    return None


def _natural(txt):
    """文字內的數字自然排序鍵（第02集 → 2）；回傳字串（可與數字混比）"""
    return re.sub(r'\d+', lambda m: m.group(0).zfill(8), txt or '')


def _episode_no(txt):
    """取『集／週／期』數字（童話世界第21集 → 21；狗狗週記第25週 → 25）"""
    for pat in (r'第\s*(\d+)\s*集', r'第\s*(\d+)\s*週', r'第\s*(\d+)\s*期', r'第\s*(\d+)\s*話'):
        m = re.search(pat, txt)
        if m:
            return int(m.group(1))
    m = re.search(r'第\s*(\d+)\s*季', txt)
    return int(m.group(1)) * 1000 if m else 10 ** 6


def _merge_show(show):
    if not show:
        return show
    return SHOW_MERGE.get(show, show)



_CN = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}


def _cn_num_key(txt):
    """同一作品多列（第一關／第二關／第三關…）→ 依中文字序排；無『第…關』者原樣。
    2026-12-28 孝瓏（Spectacular 海盜船）：三關標記被 ASCII 序排成 一→三→二，改用中文數字序。"""
    m = re.search(r'第\s*([一二三四五六七八九十]+)\s*關', txt or '')
    if not m:
        return txt or ''
    cn = m.group(1)
    if cn == '十':
        n = 10
    elif cn.startswith('十'):
        n = 10 + _CN.get(cn[1], 0)
    elif cn.endswith('十'):
        n = _CN.get(cn[0], 0) * 10
    elif '十' in cn:
        a, b = cn.split('十')
        n = _CN.get(a, 0) * 10 + _CN.get(b, 0)
    else:
        n = _CN.get(cn, 0)
    return '第%04d關' % n + txt


def tile_key(li):
    m = re.search(r'<a href="([^"]+)"', li)
    k = tolocal(m.group(1), CURPAGE[0]) if m else None
    txt = re.sub('<[^>]+>', '', li).strip()

    # ── ① 先認作品頁的實際位置（最可靠）
    # 2026-12-19 修（孝瓏 Funky Dude）：公司頁搬家後路徑變成
    #   music/company/<品牌>/<節目>/<季>/<集>/  → 舊寫法取 seg[i+1] 拿到 'company'、seg[i+2] 拿到品牌
    #   → 全部落進 unknown，等於沒有排序（Funky Dude 順序錯的根因）
    seg = k.split('/') if k else []
    if 'music' in seg:
        i = seg.index('music')
        rest = seg[i + 1:]
        if rest and rest[0] == 'company':
            rest = rest[1:]          # 去掉 company 這層
        brand = rest[0] if len(rest) > 0 else None
        show = rest[1] if len(rest) > 1 else None
    else:
        brand = None
        show = None

    # ── ② 認不到就用標題文字比對品牌別名
    if brand not in BRAND_RANK:
        for b, aliases in BRAND_ALIAS.items():
            if any(txt.startswith(a) or a == txt[:len(a)] for a in aliases):
                brand = b
                break
    if not show:
        for b, aliases in BRAND_ALIAS.items():
            for a in aliases:
                if txt.startswith(a) and len(txt) > len(a):
                    show = txt[len(a):].split()[0]
                    break
            if show:
                break

    if brand in BRAND_RANK:
        br = BRAND_RANK[brand]
        r = RANK.get(k)
        # 第二層用「節目」的網站次序（優先用 RANK 差異，取不到就用節目名自然排序）；
        # 第三層是集數，確保同節目相鄰
        show = _merge_show(show)
        so = SHOW_ORDER.get(brand, [])
        try:
            show_rank = str(so.index(show)).zfill(4) if show in so else '9' * 4
        except Exception:
            show_rank = '9' * 4
        rk = (str(10 ** 9).zfill(8) if r is None else str(r).zfill(8))
        # 2026-12-15 孝瓏（Twilight Waltz 曲目頁：使用公司裡的巧連智是先快樂版再成長版）
        #   RANK（實走使用公司頁的順序）才是正本 → 有 RANK 就先用 RANK 當第二層鍵；
        #   手寫 SHOW_ORDER 只在「兩者都認不到 RANK」時當 fallback。
        #   （巧連智 快樂版 2102 < 成長版 2127；之前 show_rank 用手寫表把成長版排前面 → 錯）
        if r is not None and brand in ('Benesse', '巧連智'):
            show_key = rk
        else:
            show_key = show_rank
        return (0, str(br), show_key, (show_rank if show_key == rk else _natural(show or '')),
                rk, str(_episode_no(txt)).zfill(8), _cn_num_key(txt), _natural(txt), txt)
    # 完全認不出 → 最後
    return (1, '99', '', '9' * 8, '9' * 8, _cn_num_key(txt), _natural(txt), txt)


UL = re.compile(r'(<ul class="entries">)((?:(?!</ul>).)*)(</ul>)', re.S)
pattern = 'music/' + (SUB or 'library') + '/**/index.html'
changed, checked = [], 0
for p in sorted(glob.glob(pattern, recursive=True)):
    try:
        h = open(p, encoding='utf-8').read()
    except Exception:
        continue
    if '<h1>' not in h:
        continue
    checked += 1
    CURPAGE[0] = p

    def fix(m):
        body = m.group(2)
        # 找出 body 內所有「使用作品」<li>（含位置），非使用類（srccap/srcframe/ytframe/blankline）不搬但保留原位
        spans = []
        for lm in re.finditer(r'<li[^>]*>.*?</li>', body, re.S):
            frag = lm.group(0)
            kind = 'src' if ('srccap' in frag or 'srcframe' in frag or 'ytframe' in frag) else ('blank' if 'blankline' in frag else 'use')
            spans.append((lm.start(), lm.end(), kind, frag))
        uses = [f for _, _, k, f in spans if k == 'use']
        if len(uses) < 2:
            return m.group(0)
        # 兩段排序：① 有網站順序的照 rank ② 沒有 rank 的維持原相對次序排最後
        known = [u for u in uses if tile_key(u)[0] == 0]
        unknown = [u for u in uses if tile_key(u)[0] != 0]
        tgt = sorted(known, key=tile_key) + sorted(unknown, key=tile_key)
        if tgt == uses:
            return m.group(0)                    # 已排序 → 完全不動
        # 重拼：使用作品槽位依序填排序後內容，非使用槽位與其餘文字（空白）原樣保留
        out, pos, ui = [], 0, 0
        for st, en, k, frag in spans:
            out.append(body[pos:st])             # 槽位前的原始文字（含空白/影片框）
            out.append(tgt[ui] if k == 'use' else frag)
            if k == 'use':
                ui += 1
            pos = en
        out.append(body[pos:])
        return m.group(1) + ''.join(out) + m.group(3)

    new, pos = [], 0
    for mm in UL.finditer(h):
        new.append(h[pos:mm.start()]); new.append(fix(mm)); pos = mm.end()
    new.append(h[pos:])
    new = ''.join(new)
    if new != h:
        changed.append(p)
        if APPLY:
            if safe_write:
                safe_write(p, new)  # p 為站根相對路徑
            else:
                open(p, 'w', encoding='utf-8').write(new)

tag = '✅ 已寫入' if APPLY else '（預覽，未寫入）'
print(f'{tag}｜掃描 {checked} 頁｜需重排 {len(changed)} 頁｜作品排序來源 {len(RANK)} 筆')
if not REPORT:
    for c in changed[:40]:
        print('  ', c)
    if len(changed) > 40:
        print(f'   …還有 {len(changed) - 40} 頁（省略顯示）')
if APPLY and changed:
    json.dump({k: v for k, v in sorted(RANK.items(), key=lambda x: x[1])},
              open(RANK_CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'排序表已存：{RANK_CACHE}')
print('提示：寫完請跑 python3 ../../bin/sync_marks.py --check 驗勾叉')
