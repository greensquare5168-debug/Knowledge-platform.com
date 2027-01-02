#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_usage_from_works.py — 曲目頁「使用作品」自動同步器（2026-12-22 孝瓏定案）

孝瓏原話：「加入同步器，會自動尋找使用作品，必須曲名、作者、專輯、連結相同」

唯一正本＝**作品頁（使用公司…的集數頁）**上的曲目列：
    <li>…<a href="外部連結" data-wl="music/library/XXX/NNN/Slug" class="wlname">曲名 - 作者</a>
        <span class="lbl">（編號 專輯名）</span><a class="same" href="/…/music/library/XXX/NNN/Slug" …>↗</a></li>

判定「這首曲目被這個作品使用」的四項必須**全部**相同（比對基準都取自曲目頁自己）：
    1. 曲名   ：數據列 text 的「曲名」部分 == 曲目頁 <h1>
    2. 作者   ：數據列 text 的「作者」部分 == 曲目頁 <div class="albumartist">
    3. 專輯   ：數據列 lbl（去掉括號）== 曲目頁麵包屑的專輯段（「編號 專輯名」）
    4. 連結   ：data-wl 路徑 == 曲目頁自己的路徑
（文字不計大小寫差異；HTML 實體先還原。四項有任何一項不符 → 不算這首的使用作品）

同步動作（只動曲目頁的「使用作品」<ul class="entries"> 內的使用列）：
    A. 補：作品頁有 data-wl 指向這首、且四項都相符，但曲目頁清單沒有 → 在清單貼上對應 <li>
       （文字＝作品頁 <h1>；url＝站台絕對路徑 /Knowledge-platform.com/…/；段落標記 lbl 只在
        有把握由作品頁 unit data-label 推出的節目才寫，其他留空不加括號）
    B. 刪：曲目頁清單有列，但沒有任何作品頁的 data-wl 四項相符 → 刪掉該 <li>（誤配）
    其他列（外部連結、非曲目頁、沒有 data-wl 的舊式作品頁）不動。

保護：
  - 只認曲目頁（有 <div class="albumartist"> 且無 class="albumhero"）
  - 只認有 data-wl 的作品頁列（沒有 data-wl 的作品頁列無法驗證 → 不動）
  - 使用作品排序交給 sync_usage_order.py；本腳本 --apply 之後請接著跑它
  - 寫檔一律走 safe_html.safe_write（li 數量下降時用 tag_tolerance=0.0）

用法（在 網站demo2/ 下）：
    python3 bin/sync_usage_from_works.py --report   # 只統計（預設）
    python3 bin/sync_usage_from_works.py --check    # 列出要改的頁（有 diff exit 1）
    python3 bin/sync_usage_from_works.py --apply    # 寫入（走 safe_html）
    python3 bin/sync_usage_from_works.py --apply --show library/MAT/215/Darktown-Strut
"""
import argparse
import glob
import html
import json
import os
import re
import sys
import urllib.parse
from collections import defaultdict

SYS_PATH = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SYS_PATH)
try:
    from safe_html import safe_write
except Exception:  # pragma: no cover
    safe_write = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = 'music'
SITE_HOST = '/Knowledge-platform.com/'
WORK_GLOB = os.path.join(LIB, 'company', '**', 'index.html')
TRACK_GLOB = os.path.join(LIB, 'library', '**', 'index.html')

# 曲目頁合併對照（孝瓏指定合併，例 2026-12-27 Sneaky Suburbia／Mambo → Sneaky Combo）
# 舊曲目頁已下架；作品頁若還留著舊 data-wl → 一律視同新曲目頁（避免同步器把舊頁復活）
_TRACK_ALIAS = {}
try:
    _alias_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'track_alias.json')
    if os.path.isfile(_alias_path):
        _raw = json.load(open(_alias_path, encoding='utf-8'))
        _TRACK_ALIAS = {k: v for k, v in _raw.items() if not k.startswith('_')}
except Exception:
    _TRACK_ALIAS = {}


def canon_track(tp):
    """舊曲目頁路徑 → 合併後的新曲目頁路徑"""
    p = os.path.normpath(tp)
    seen = set()
    while p in _TRACK_ALIAS and p not in seen:
        seen.add(p)
        p = os.path.normpath(_TRACK_ALIAS[p])
    return p

WL_RE = re.compile(r'data-wl="([^"]+)"')
WLNAME_RE = re.compile(
    r'data-wl="([^"]+)"[^>]*class="wlname"[^>]*>([\s\S]*?)</a>'
    r'(?:\s*<span class="lbl">([^<]*)</span>)?')
CRUMB_RE = re.compile(r'<div class="crumb">([\s\S]*?)</div>')
A_TXT_RE = re.compile(r'<a[^>]*>([\s\S]*?)</a>')
H1_RE = re.compile(r'<h1>([\s\S]*?)</h1>')
ART_RE = re.compile(r'<div class="albumartist">([\s\S]*?)</div>')

# ── 工具 ────────────────────────────────────────────────
def txt(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def litxt(s):
    """把 <li> 或 <a> 內容壓成可比較的純文字（去 span 標籤、壓空白）"""
    return re.sub(r'\s+', ' ', txt(s)).strip()


def norm_href(href, page):
    """任何站內連結 → 'music/…/index.html'（站根相對，與 data-wl 同格式）"""
    p = href.split('#')[0].split('?')[0]
    if p.startswith('http'):
        m = re.match(r'https?://[^/]+(/Knowledge-platform\.com/.*)$', p)
        if not m:
            return None
        p = m.group(1)
    if p.startswith(SITE_HOST):
        q = urllib.parse.unquote(p[len(SITE_HOST):])
    elif p.startswith('/'):
        return None
    else:
        q = os.path.normpath(os.path.join(os.path.dirname(page), urllib.parse.unquote(p)))
    q = q.replace('\\', '/')
    if not q.endswith('.html'):
        q = q.rstrip('/') + '/index.html'
    q = os.path.normpath(q)
    if not q.startswith(LIB + '/'):
        q = os.path.join(LIB, q)
    return q


def abs_url(rel):
    """'music/library/XXX/NNN/Slug/index.html' → '/Knowledge-platform.com/music/library/XXX/NNN/Slug/'"""
    d = rel[:-len('index.html')] if rel.endswith('/index.html') else rel
    return SITE_HOST + d


def track_identity(path):
    """曲目頁 → (曲名, 作者, 專輯「編號 專題名」)"""
    h = open(path, encoding='utf-8', errors='ignore').read()
    h1 = H1_RE.search(h)
    art = ART_RE.search(h)
    cr = CRUMB_RE.search(h)
    if not (h1 and art and cr):
        return None
    album = ''
    parts = [litxt(x) for x in A_TXT_RE.findall(cr.group(1))]
    if len(parts) >= 3:
        # 麵包屑：… / 品牌 / 專輯（最後一個 <a> 是專輯；曲名在 </a> 之後）
        album = parts[-1].strip('/ ')
    return (litxt(h1.group(1)), litxt(art.group(1)), album)


def norm_cmp(s):
    """比對用的正規化（寬鬆）：只留英數與中文、全部串起來
    "Child's Play" ≡ "Childs Play"；"Tease And Squeeze" ≡ "Tease and squeeze"
    """
    s = re.sub(r'\s+', ' ', html.unescape(s)).strip().casefold()
    return re.sub(r'[^0-9a-z\u4e00-\u9fff]+', '', s)



_ALBUM_DASH = re.compile(r'^([A-Za-z0-9][A-Za-z0-9.\-]*?)\s+-\s+(.*)$')


def norm_album(s):
    """專輯名稱正規化（寬鬆）：只留英數與中文、全部串起來
    'M-004 - Comedy Cocktail' ≡ 'M-004 Comedy Cocktail' ≡ 'HIB-537 06C Children 7' ≈ 'HIB-537-06C - Children 7'
    """
    s = re.sub(r'\s+', ' ', html.unescape(s)).strip().strip('（）()').strip().casefold()
    return re.sub(r'[^0-9a-z\u4e00-\u9fff]+', '', s)



def strip_lbl(s):
    return s.strip().strip('（）()').strip()



# ── 段落標記（單位 data-label）推導：與 sync_tonghua_labels 同邏輯（通用版） ──
UNIT_RE = re.compile(r'<div class="unit[^>]*data-label="([^"]*)"')
SKIP_LABELS = ('哥哥姐姐', '廣告後片段', '動畫')
SUBTAIL_LABELS = ('哥哥姐姐', '動畫')
# 2026-12-27 20:39 孝瓏：「『下段預告』不需要，因為它是整集的」→ FUN輕鬆 集數頁不標「下段預告」
# （不再把它當 SUBTAIL；也不列 FUN_EASY_DROP_BIG──它是普通段，只要不標就好）
TOKEN = re.compile(
    r'<div class="blankline"'
    r'|<li(\s[^>]*)?>'
    r'|<div class="unit([^>]*)data-label="([^"]*)"'
    r'|<span class="role">([^<]*)</span>'
    r'|data-wl="([^"]+)"'
)

BLANKLI_RE = re.compile(r'class="[^"]*(?:blankline|sep)')
ROLE_SKIP = ('標題', '回來')

# 2026-12-27 13:37 孝瓏：「Duckling March 大和 優子曲目頁 YOYO點點名 WOW(1) 要標記標題，
#   Worms 曲目頁只顯示作品不加標記，加入同步器，但與其他作品不相通」
#   → YOYO點點名「圖像單元」shape 頁的 <span class="role">標題</span> 也要當段落標題
#     （其他作品的 span.role「標題」是曲目列註記 Ⓢ標題，照舊 ROLE_SKIP 不動）。
#   ⚠️ 只認 shape 路徑（YOYO-Roll-Call/shape/）→ 與其他作品不相通，不外擴。
SHAPE_PATH_RE = re.compile(r'/shape/[^/]+/')


def is_shape_page(path=''):
    p = '/' + (path or '').replace(os.sep, '/').lstrip('/')
    return bool(SHAPE_PATH_RE.search(p))


# 2026-12-27 孝瓏：「大頭小狀元(包括YOYO小狀元)加個同步器，只有大頭、香蕉哥哥、人物、
#   香博士時間、狀元小常識、簡介段落的音樂才標記」
#   → 這兩族的集數頁「段落標記」只採白名單；其餘段落（達人／狀元／廣告後片段／片尾曲／
#     下集預告／前集提要…）不寫段落標記（列照樣列，只是不加括號）。
#   ⚠️ 認定範圍只看資料夾（Bighead-Little-Champion／YOYO-Little-Champion）——
#     不能看內文「大頭小狀元」字樣：健康即時通頁的 CSS 註解也提到，會誤中。
CHAMPION_WHITELIST = ('大頭', '香蕉哥哥', '人物', '香博士時間', '狀元小常識', '簡介')
# 可樂球光碟小標例外：不成「大標＋小標」的（整個遊戲的畫面）
KORASHO_NO_BIG = ('大過關畫面', '引導', '字幕')  # 2027-01-02 孝瓏：「字幕」只標自己（不吃大標）  # 2026-12-28 孝瓏：例外只有片頭曲／引導／大過關畫面；「主畫面」要吃大標（公益任務 主畫面）
CHAMPION_PATH_RE = re.compile(r'(?:Bighead-Little-Champion|YOYO-Little-Champion)/')


def is_champion_page(h, path=''):
    if path and CHAMPION_PATH_RE.search(path.replace(os.sep, '/')):
        return True
    return bool(re.search(r'<h1>(大頭小狀元|YOYO小狀元)', h or ''))


# 2026-12-27 12:32 孝瓏：「Techno-Kids、Jay Bee 的人物標記也加入同步器」
#   → 「人物」段＝每集不同的人物段：{職稱} {人名}（達人／狀元／教練／老師／訓練師／解說員／
#     團長／廠長／主任／郵差／農夫／大王…）；達人＝人物（12:07 孝瓏）→ 一律算白名單。
#   → 人物段的形式是「職稱 + 空白 + 人名」（至少兩段、無括號）；節目單元
#     （下集預告／前集提要／廣告後片段／片尾曲／每日一字）不算。
CHAMPION_NON_PERSON = ('下集預告', '前集提要', '廣告後片段', '片尾曲', '每日一字',
                       '匯川劇場', '片頭曲')
# 人物段的判定：形式＝「職稱＋空白＋人名」（1–2 段，無括號）
#   → 中文職稱 2-5 字；職稱字樣不限（裁縫師／家管員／花農／郵差／鄉長／魔術師／老闆／經理…）
#   → 但必須「有空格」把職稱和人名分開（否則整句只是一段 → 不算人物段）
def champion_ok(lab):
    """白名單：完全同名、白名單名＋子題（「狀元小常識 蠶是完全變態的昆蟲」）、
    或人物段（「冰淇淋達人 謝文隆」、「直排輪教練 陳柏翰」、「香蕉狀元 李成地」）"""
    lab = (lab or '').strip()
    if lab in CHAMPION_WHITELIST:
        return True
    if any(lab.startswith(w + ' ') for w in CHAMPION_WHITELIST):
        return True
    if any(lab == x or lab.startswith(x + ' ') for x in CHAMPION_NON_PERSON):
        return False
    # 人物段：職稱 人名（可有多位，用／分隔）
    #   · 「職稱 人名」→ 有空白＋職稱 ≤6 字＋人名 ≥1 字
    #   · 「職稱＋人名」黏在一起（如「張教練」）也很常見，但只在名稱像人名（2-4 字、
    #     且結尾是職稱字樣）時放行
    parts = [x.strip() for x in re.split(r'[／/]', lab) if x.strip()]
    if not parts:
        return False
    if all(' ' in x and len(x.split(' ', 1)[0]) <= 6 and len(x.split(' ', 1)[1]) >= 1 for x in parts):
        return True
    if all(2 <= len(x) <= 4 and re.search(r'(達人|狀元|教練|老師|郵差|老闆|師傅|大師)$', x) for x in parts):
        return True
    return False


# 2026-12-27 12:13 孝瓏：「Techno-Kids和jay bee的人物標記不要刪」
#   → 這兩首曲目頁的（人物）括號是每集受訪人物，12:01 白名單把它們一起清掉
#     （Techno-Kids 27 筆、Jay-Bee 38 筆）→ 特例復原：不做白名單過濾
#     ⚠️ 12:32 孝瓏：「也加入同步器」→ champion_ok() 已認人物段，這兩個例外留著當保險，
#        但 12:32 起不再需要（人物段一律放行）。
KEEP_LABEL_TRACKS = ('music/library/COSMOS/375-268/Techno-Kids',
                     'music/library/ATMOS/168/Jay-Bee')


def keep_label_track(wl):
    w = (wl or '').replace(os.sep, '/')
    return any(KEEP_LABEL_TRACKS and w.startswith(k) for k in KEEP_LABEL_TRACKS)


def section_map(h, path=''):
    """data-wl → 段落標記（list，照頁面順序；同一首出現多次會有 2 筆）

    2026-12-27 孝瓏：「不是每次都要加標記…要看空行」
      · 段落標題（.unit 大標／.unit.sm 小標／<span class=role>）只管
        **標題之後、第一個空行之前**的曲目（active=True）
      · 空行（<div class="blankline"> 或 <li class="blankline">）→ active=False
        → 空行之後的曲目屬普通段落，不寫段落標記（只顯示作品名）
      · 下一個段落標題／小標出現 → 又 active
      · 「哥哥姐姐」/「動畫」小標接在目前段落後（cur + ' ' + sub）
      · 「廣告後片段」→ 不標記
      · 例外：巧連智 CD 頁（Benesse/*/...）小標後空行仍算同一個單元 → 不重置，
        改由該 <li class="blankline"> 之後若再無小標則維持原 active
    """
    out = {}
    cur = None
    sub = None
    active = False
    cur_big = ''      # 巧連智學習版 DVD：目前單位大標（data-label，去數字）｜2026-12-28 11:23
    # 巧連智（Benesse）成長版 DVD 頁：單元第 1 列（<li class="u4-after-unit">）後面那個
    # <li class="blankline"> 不重置 active（段內還有曲目 → 算同一段落）。
    # 孝瓏 2026-12-27 12:09：「Hat & Cane 曲目頁裡的巧連智成長版 2010年03月號 DVD
    #   要標記文字好好玩 手」→ 該段（6 文字好好玩 手）的標題列→li.blankline→3 首
    #   被空行切掉沒標。只限 Benesse成長版dvd/ 這群頁，其他頁照原空行規則。
    _p = (path or '').replace(os.sep, '/')
    # 2026-12-30 目錄改名：Benesse/Grow/Benesse成長版dvd → Benesse/Grow/DVD（新舊都認）
    is_benesse = ('Benesse成長版dvd' in _p) or ('/Benesse/Grow/DVD/' in (_p + '/'))
    # 2026-12-28 11:23 孝瓏：「Unicycle Show 曲目頁的巧連智學習版 2011年04月號 DVD 要標記
    #   『數的樂園 立體形狀變變變 標題、英語好好玩 How do you get there? 標題』」
    #   → 巧連智學習版 DVD（Benesse/Learn/DVD/…）頁的 <span class="role">標題</span>
    #     也要當段落標題（該列就是「標題曲」＝Unicycle Show）。
    #     ⚠️ 只認 Benesse/Learn/DVD/ 路徑；其他 Benesse 頁的 span.role「標題」照舊忽略。
    learn_dvd_page = '/Benesse/Learn/DVD/' in ((path or '').replace(os.sep, '/') + '/')
    # 圖像單元（shape）頁：<span class="role">標題</span> 當段落標題（僅限 shape 路徑）
    shape_page = is_shape_page(path)
    # 2026-12-27 14:41 孝瓏：「wow信箱同步器，除了 Belly Laughs 曲目頁要標記標題，
    #   Secret Agent 曲目頁要標記人物(香Q博士、美莓老師、瓜子教授、甜在心、O伊喔)，
    #   其他空行後的曲目曲目頁只要顯示作品」
    #   → WOW信箱集數頁（unit/WOW-Mailbox/）的 <span class="role">標題</span> 也要當段落標題
    #     （那一列就是「標題曲」＝Belly Laughs）。其他作品頁的 span.role「標題」照舊忽略。
    wow_page = bool(re.search(r'/unit/WOW-Mailbox/', (path or '').replace(os.sep, '/')))
    # 2027-01-01 孝瓏：「海苔小食堂…只有 London Bridge Is Falling Down 曲目頁要標記標題，
    #   之後空行後的曲目只顯示作品」（同 WOW 規則）→ 只認 unit/Seaweed-Little-Canteen 路徑
    seaweed_page = bool(re.search(r'/unit/Seaweed-Little-Canteen/', (path or '').replace(os.sep, '/')))
    # 2026-12-27 15:02 孝瓏：「滴答兔與小勇士的三個『標題』改成說明，
    #   像下面空行曲目也要加『遊戲』小標」
    #   → 滴答兔與小勇士（PTS/Fruity-Pie/Fruity-Pie-滴答兔與小勇士/）頁：
    #      ① <span class="role">說明</span> → 當段落標題（原本「標題」已改成「說明」）
    #      ② 空行後的曲目 → 段落標題是「遊戲」小標（Page 上 unit sm data-label="遊戲"）
    #      ⚠️ 只認滴答兔這群頁。
    tidatu_page = '/Fruity-Pie/Fruity-Pie-滴答兔與小勇士/' in ((path or '').replace(os.sep, '/') + '/')
    # 2027-01-02 13:0x 孝瓏：「流言追追追同步器：要大標加小標，片頭尾曲除外」
    #   → 公視 流言追追追（PTS/Buzz-Go-Go-Go）集數頁：標記＝大標（div.unit）＋小標（div.unit.sm），
    #     如「大標 小標」；片頭曲／片尾曲例外 → 只寫自己、不吃大標（片尾曲是 unit sm、片頭曲是 span.role）
    #   ⚠️ 只認 PTS/Buzz-Go-Go-Go 路徑，不外擴到其他節目。
    is_buzz = '/PTS/Buzz-Go-Go-Go/' in ((path or '').replace(os.sep, '/') + '/')
    BUZZ_NO_BIG = ('片頭曲', '片尾曲')
    # 2026-12-27 12:34 孝瓏：「巧連智dvd加入同步器段落不需標記數字，另外這個同步器是巧連智dvd，
    #   不要與其他的干擾」→ 去數字只限巧連智（Benesse）頁；其他節目（YOYO點點名專輯等）
    #   標記維持原樣（含數字），不要被本次規則影響。
    # （12:34）去數字頁：巧連智（Benesse）頁 + YOYO點點名（含專輯頁／集數頁）
    is_benesse_dvd = 'Benesse' in _p or 'YOYO-Roll-Call' in _p or 'YOYOTV' in _p
    # 2026-12-27 16:14 孝瓏：「YOYO嘻遊記 第15季 第13集 鬥臺北 不再怕輸養成班的 Baby Bossa 請移至
    #   Turn On To 下方，曲目頁標記『唱遊麵線 分享最歡樂』也刪掉，只顯示作品」
    #   → YOYO嘻遊記（YOYO-Fun-Travelogue）集數頁：段落標記不寫（只顯示作品名）；
    #     曲目頁的使用作品列也不帶（段落）括號。
    #     ⚠️ 只認 YOYO-Fun-Travelogue 路徑（其他 YOYOTV 節目照舊）。
    no_seg_label = 'YOYO-Fun-Travelogue' in _p
    NO_SEG_PAGE = 'YOYO-Fun-Travelogue/S15/EP13/'
    # 2026-12-27 孝瓏：「Sidekick 曲目頁…巧連智中年級版 2016年11月號 作文探險隊CD
    #   來寫日記吧！要標記來寫日記吧！，雖然標題包含，但是裡面有很多曲目」
    #   → 作文探險隊 CD 頁每集的「第 1 段」＝該集主題（標題也寫了），但它跟其他 7、8
    #     段並列在同一頁 → 曲目還是要標段落名（不能因為標題含了就省掉）。
    #   → 這群頁的第 1 個 unit（標題含該單元名）→ 空行後仍維持激活直到下一個 unit。
    #   （其餘段落照原規則：空行後＝普通段落不標）
    first_unit_keep = False
    if '作文探險隊CD' in h and '知識閱讀本CD' not in h:
        mm0 = UNIT_RE.search(h)
        if mm0:
            hh1 = H1_RE.search(h)
            title0 = litxt(hh1.group(1)) if hh1 else ''
            lab0 = re.sub(r'^\d+\s*', '', html.unescape(mm0.group(1)).strip()).strip()
            if lab0 and lab0 in html.unescape(title0):
                first_unit_keep = True
    champion = is_champion_page(h, path)
    # 2026-12-27 13:54 孝瓏：「可樂球光碟曲目頁標記是大標加小標，除了大過關畫面，
    #   因為大過關畫面是整個遊戲的」
    #   → 巧連智低年級版 可樂球光碟（Korasho-Disc）頁：
    #      ① 標記＝大標＋小標（「森林ABC 遊戲3」）
    #      ② 例外：「大過關畫面」小標不成段 → 只用自己的名字、不吃前面的大標
    #      ⚠️ 只認 Korasho-Disc 路徑，不外擴到其他巧連智頁。
    _korasho = (path or '').replace(os.sep, '/')
    # 2026-12-27 14:49 孝瓏：「互動遊戲學習光碟的同步器要跟可樂球光碟一樣，也是大標加小標，
    #   除了大過關畫面，像 Kid Dance 曲目頁巧連智中年級版 2014年06月號 互動遊戲學習光碟
    #   希臘幻境歷險標記應該寫『冥界 尋找水晶開關、冥界 拼圖線索』」
    #   → 互動遊戲學習光碟（Interactive-Game-Learning-Disc）比照可樂球光碟同一套規則
    is_korasho = ('Korasho-Disc' in _korasho) or ('Interactive-Game-Learning-Disc' in _korasho)
    # 2026-12-27 20:37 孝瓏：「YOYO FUN輕鬆同步器，曲目頁標記要大標加小標，像 Royal Dessert
    #   曲目頁要標記『小籠包VS漢堡包 臘味飯的由來』」
    #   → YOYO FUN輕鬆 / 黑蕉FUN輕鬆 集數頁（.unit 大標 → .unit.sm 小標）標記＝大標＋小標
    #     ① 大標（.unit，如 小籠包VS漢堡包／黑蕉急急問／YOYO FUN一下…）→ 記住 big，該段曲目只寫大標名
    #     ② 小標（.unit.sm，如 臘味飯的由來／啦啦隊）→ 大標＋' '＋小標（除非小標自己已含大標名）
    #     ③ 片尾曲（.unit.sm）→ 只寫自己（不吃大標）
    #     ④ 空行後的普通段落 → 照原規則不標
    is_fun_easy = ('/YOYO-Fun-Easy/' in _korasho) or ('/Black-Banana-Fun-Easy/' in _korasho)
    # 2027-01-01 孝瓏：狗狗週記（Momokids/狗狗週記）段落標記：
    #   片頭曲／簡介 role → 標記自己；狗狗WHY WHY（標題段）／狗狗從軍記／案發現場 → 大標名；
    #   名單（unit sm）→ 大標＋' 名單'（如 狗狗WHY WHY 名單）；片尾曲（unit sm）→ 片尾曲；
    #   空行後的曲目 → 不標（只顯示作品）。
    is_dog = '/Momokids/狗狗週記/' in (_p + '/')
    # 2027-01-01 孝瓏：知識閱讀本CD（Benesse/Lower-Grade/Knowledge-Reading-Book）規則
    #   大標（div.unit，去開頭數字）＋小標（div.unit.sm）；標題 role → 大標＋' 標題'；
    #   空行後 → 只寫大標名（所在曲目名稱）；片尾曲小標也是大標＋' 片尾曲'。
    #   ⚠️ 只認 Knowledge-Reading-Book 路徑（CD），不與其他節目混。
    is_krb = ('/Benesse/Lower-Grade/Knowledge-Reading-Book/' in (_p + '/') or
              '/Benesse/Middle-Grade/Writing-Adventure-Team/' in (_p + '/'))
    # 2027-01-02 10:39 孝瓏：巧連智低年級版 DVD 頁（Benesse/Lower-Grade/DVD）
    #   「It's A Xmas Song 曲目頁要標記『人體科學遊戲(一) 小紅帽力氣大 可樂球時間 標題』，
    #     Mais Ou Est Donc Ornicar 要標記『人體科學遊戲(一) 小紅帽力氣大 可樂球時間』」
    #   → 大標（unit，去開頭數字）＋ 小標（unit sm，如 可樂球時間）＝一段；
    #     該段裡的「標題」曲再加「 標題」；空行不切段
    is_lgdvd = '/Benesse/Lower-Grade/DVD/' in (_p + '/')
    # 2026-12-27 20:40 孝瓏：「是『小籠包VS漢堡包 刈包的特色』」
    #   → FUN輕鬆 集數頁：第一圓大標（每集固定那個，如 小籠包VS漢堡包／小籠包與漢堡包）
    #     之後的圓大標（後寫的 刈包的特色／三明治的特色／珍珠奶茶的特色…）也是小標之分
    #     → 它們往後一直吃「第一大標」當 prefix（不再被當成新大標蓋掉）
    fun_easy_h1_done = False
    # 2026-12-27 20:39 孝瓏：「『下段預告』不需要，因為它是整集的」
    #   → FUN輕鬆 集的「下段預告」（整集共用）不寫段落標記（不 active），也不吃大標
    FUN_EASY_DROP_BIG = ('下段預告',)
    # 2026-12-27 20:42 孝瓏：「是要標記，但是只標自己，像片頭尾曲」→ 下段預告也丟 big（可保留，但不再用）
    # 集尾固定段名稱（不吃大標、也不算第一大標）
    # 2026-12-27 20:46 孝瓏：「黑蕉急急問」→ 黑蕉急急問 是小標要全吃大標（不是固定段）→ 從清單拿掉
    FUN_EASY_NO_BIG = ('片尾曲', '片頭曲', '黑蕉記者會', '黑蕉偵探社', '黑蕉FUN一下', 'YOYO偵探社')
    FUN_EASY_RESET_TOPS = ('YOYO FUN一下', '黑蕉FUN一下')
    # 2026-12-27 20:43 孝珀：「黑蕉急急問也是小標，小籠包VS漢堡包才是大標」
    #   → 這些雖然在頁面上是 .unit 大標，但對同步器來說是小標（吃大標 prefix），
    #     只寫自己；不吃大標，也不當成大標
    FUN_EASY_SUB_ONLY = ('黑蕉記者會', '黑蕉偵探社', 'YOYO偵探社',
                         'YOYO FUN一下', '黑蕉FUN一下', '黑蕉fun一下')

    def _fun_easy_no_big(l):
        return (l in FUN_EASY_NO_BIG
                or any(l.startswith(x) for x in FUN_EASY_RESET_TOPS)
                # 「黑蕉fun一下」（全小寫 f）也是一樣
                or 'fun一下' in l or 'FUN一下' in l
                or any(l.startswith(x) for x in FUN_EASY_SUB_ONLY))
    # 2026-12-27 15:10 孝瓏：「引導和主畫面也是整個遊戲的，跟大過關畫面一樣」
    #   → 大標叫「引導」「主畫面」時也不吃前面的段落（只寫自己的名字）
    big = None
    lgdvd_base = ''          # 巧連智低年級版 DVD：不含「標題」的段名（big [sm]）
    last_lab = ''
    seen_first = False
    in_first = False
    first_label = ''
    blank_li_seen = False
    for m in TOKEN.finditer(h):
        t = m.group(0)
        # 第一段（作文探險隊 CD 的主題段）→ 空行不重置 active（只管到第 2 個 unit 出現）
        keep_first = in_first
        if t.startswith('<div class="blankline"'):
            sub = None
            active = True if keep_first else False
            blank_li_seen = False
            if is_korasho:
                last_lab = ''   # 空行切断「續小標」判斷
            # 2027-01-01 孝瓏：狗狗週記的 狗狗WHY WHY／狗狗從軍記 段，空行後仍只標單元名
            if is_dog and big in ('狗狗WHY WHY', '狗狗從軍記'):
                active = True
                cur = big
            if is_krb and big:
                active = True
                cur = big
            # 2027-01-02 13:33 孝瓏：「像 Bender 曲目頁要標記『可樂溶解牙齒？ 實驗 Part I』」
            #   → 流言追追追段內的空行不切段：空行後的曲目仍吃眼前的大標
            if is_buzz and big:
                active = True
                cur = big
        elif m.group(1) is not None:
            if BLANKLI_RE.search(m.group(1)) or (is_krb and 'u4-pre-unit-blank' in (m.group(1) or '')):
                sub = None
                if is_dog and big in ('狗狗WHY WHY', '狗狗從軍記'):
                    active = True
                    cur = big
                if is_krb and big:
                    active = True
                    cur = big
                # 2026-12-28 10:44：shape 圖像單元頁（<span class="role">標題</span> 後
                #   第一個 li.blankline）→ 標題段到空行為止，空行後只顯示作品（不吃標題）
                #   → 空行照常重置 active（原本被 is_benesse 當段內空行不重置，會誤延續）
                if shape_page:
                    active = False
                elif is_benesse and not blank_li_seen:
                    blank_li_seen = True   # 段內第一個 li.blankline（標題列後）不重置
                else:
                    active = True if keep_first else False
                    blank_li_seen = False
                if is_krb and big:
                    active = True
                    cur = big
                if is_lgdvd and big:
                    active = True
                    cur = big
                if is_buzz and big:
                    active = True
                    cur = big
        elif m.group(3) is not None:
            lab = html.unescape(m.group(3)).strip()
            if lab in SUBTAIL_LABELS:
                sub = lab
                active = True
            elif lab == '廣告後片段':
                sub = None
                active = False
            elif lab and lab not in SKIP_LABELS:
                # 段落標題一律是新段落（含小標：料理甜甜圈「開場」→「材料」→「美味開動」）
                # 2026-12-27 13:54 孝瓏：「可樂球光碟曲目頁標記是大標加小標，除了大過關
                #   畫面，因為大過關畫面是整個遊戲的」→ 巧連智低年級版 可樂球光碟頁：
                #     ① 標記＝大標＋小標（「森林ABC 遊戲3」）
                #     ② 例外：「大過關畫面」小標不成段 → 只用自己的名字、不吃前面的大標
                #     ③ 續小標（命名跟上一首標記相同）→ 不重置，同一段繼續（空行不切段）
                #   ⚠️ 只認 Korasho-Disc 路徑，不外擴到其他巧連智頁。
                if is_fun_easy and m.group(2) is not None:
                    is_big = 'sm' not in (m.group(2) or '')
                    if lab in FUN_EASY_DROP_BIG:
                        # 下段預告（整集共用）→ 不標記
                        cur = None
                        sub = None
                        active = False
                        last_lab = ''
                    elif is_big and _fun_easy_no_big(lab):
                        # 片頭曲／片尾曲／黑蕉記者會／黑蕉偵探社／黑蕉fun一下…＝集合固定段
                        #   → 只寫自己、不吃大標；大標 big 不重置（後面啦啦隊仍吃原本的大標）
                        # 2026-12-27 20:46 孝瓏：「黑蕉急急問」← 重複貼代表黑蕉急急問 要 吃大標
                        #   → 它已從 _fun_easy_no_big 排除（改成 FUN_EASY_NO_BIG 不含小標段）
                        cur = lab
                        sub = None
                        active = True
                        last_lab = ''
                    elif is_big and not fun_easy_h1_done:
                        # FUN輕鬆 第一圓大標（每集固定那個，如 小籠包VS漢堡包／小籠包與漢堡包）
                        big = lab
                        fun_easy_h1_done = True
                        cur = lab
                        sub = None
                        active = True
                        last_lab = ''
                    elif is_big:
                        # 第一圓大標後的圓大標（刈包的特色／三明治的特色／珍珠奶茶的特色…）
                        # → 當小標：標記＝第一大標 ＋ ' ' ＋ 它（孝瓏 20:40：「是『小籠包VS漢堡包 刈包的特色』」）
                        #   但後續小標（刈包的由來）還是照舊：大標＋小標（不吃這個圓大標）
                        cur = ((big + ' ' + lab)
                               if (big and not lab.startswith(big)) else lab)
                        sub = None
                        active = True
                        last_lab = ''
                    elif lab in FUN_EASY_NO_BIG or any(lab.startswith(x) for x in FUN_EASY_RESET_TOPS):
                        cur = lab
                        sub = None
                        active = True
                        last_lab = ''
                    elif not lab:
                        cur = big
                        active = True
                    else:
                        _klab = ((big + ' ' + lab)
                                 if (big and not lab.startswith(big)) else lab)
                        if last_lab and _klab == last_lab:
                            cur = last_lab
                        else:
                            cur = _klab
                        active = True
                    sub = None
                    blank_li_seen = False
                elif is_korasho and m.group(2) is not None:
                    is_big = 'sm' not in (m.group(2) or '')
                    if is_big:
                        # 2026-12-28 孝瓏：「除了片頭曲、引導、大過關畫面標註自己，
                        #   其他大標加小標」→ 「主畫面」不再是例外 → big 保留
                        # （公益任務 主畫面）
                        big = None if lab in KORASHO_NO_BIG else lab
                        cur = lab
                        sub = None
                        active = True
                        last_lab = ''
                        # 大標後到第一個空行前的曲目（還沒任何小標）→ 只寫大標名
                        cur = lab
                    elif not lab:
                        cur = big
                        active = True
                    else:
                        if lab in KORASHO_NO_BIG:
                            # 2026-12-27 15:10 孝瓏：「引導和主畫面也是整個遊戲的，跟大過關畫面一樣」
                            #   → 小標只寫自己的名字，不吃前面的大標
                            _klab = lab
                        else:
                            _klab = ((big + ' ' + lab)
                                     if (big and not lab.startswith(big)) else lab)
                        if last_lab and _klab == last_lab:
                            cur = last_lab          # 續小標 → 同一段繼續
                        else:
                            cur = _klab
                        active = True
                    sub = None
                    blank_li_seen = False
                elif tidatu_page and m.group(2) is not None:
                    # 2026-12-28 18:30 孝瓏：「滴答兔與小勇士同步器，標記要大標加小標，
                    #   除了引導和大過關畫面只標註自己」
                    #   → 滴答兔與小勇士各關（div.unit 大標，如 第一關 DOREMI音樂田）
                    #     ＋ 小標（div.unit.sm，如 遊戲）→ 標記＝「大標 小標」
                    #   例外（只寫自己、不吃大標）：引導／大過關畫面
                    #   （片頭曲等 role 標記在另一分支處理）
                    is_big = 'sm' not in (m.group(2) or '')
                    if is_big:
                        big = None if lab in KORASHO_NO_BIG else lab
                        cur = lab
                        active = True
                    elif not lab:
                        cur = big
                        active = True
                    else:
                        if lab in KORASHO_NO_BIG:
                            _klab = lab
                        else:
                            _klab = ((big + ' ' + lab)
                                     if (big and not lab.startswith(big)) else lab)
                        if last_lab and _klab == last_lab:
                            cur = last_lab
                        else:
                            cur = _klab
                        active = True
                    sub = None
                    blank_li_seen = False
                elif is_dog and m.group(2) is not None:
                    is_big = 'sm' not in (m.group(2) or '')
                    if is_big:
                        big = lab
                        cur = lab
                    else:
                        if lab == '片尾曲':
                            cur = '片尾曲'
                        elif lab in ('名單', '案發現場'):
                            cur = ((big + ' ' + lab) if (big and not lab.startswith(big)) else lab)
                        else:
                            cur = lab
                    sub = None
                    active = True
                    blank_li_seen = False
                elif is_krb and m.group(2) is not None:
                    is_big = 'sm' not in (m.group(2) or '')
                    _base = re.sub(r'^\d+\s*', '', lab).strip() or lab
                    if is_big:
                        big = _base
                        cur = _base
                    else:
                        cur = ((big + ' ' + _base) if (big and not _base.startswith(big)) else _base)
                    sub = None
                    active = True
                    blank_li_seen = False
                elif is_buzz and m.group(2) is not None:
                    is_big = 'sm' not in (m.group(2) or '')
                    if is_big:
                        big = lab
                        cur = lab
                    elif not lab:
                        cur = big
                    elif lab in BUZZ_NO_BIG:
                        cur = lab
                    else:
                        cur = ((big + ' ' + lab)
                               if (big and not lab.startswith(big)) else lab)
                    sub = None
                    active = True
                    blank_li_seen = False
                elif is_lgdvd and m.group(2) is not None:
                    is_big = 'sm' not in (m.group(2) or '')
                    _base = re.sub(r'^\d+\s*', '', lab).strip() or lab
                    if is_big:
                        big = _base
                        cur = _base
                        lgdvd_base = _base
                    elif _base == '片尾曲':
                        cur = '片尾曲'
                        lgdvd_base = '片尾曲'
                    else:
                        cur = ((big + ' ' + _base) if (big and not _base.startswith(big)) else _base)
                        lgdvd_base = cur
                    sub = None
                    active = True
                    blank_li_seen = False
                else:
                    cur = lab
                    sub = None
                    active = True
                    blank_li_seen = False
                cur_big = re.sub(r'^\d+\s*', '', lab).strip()
                if first_unit_keep:
                    # 第 1 個 unit 之後就關掉 keep_first；第 1 個 unit 本身設 in_first
                    if seen_first:
                        in_first = False
                        first_unit_keep = False   # 之後任何 unit 都不要再打開
                    else:
                        seen_first = True
                        in_first = True
                        first_label = lab
        elif m.group(4) is not None:
            lab = html.unescape(m.group(4)).strip()
            # 「標題」是曲目列的註記（Ⓢ標題），不是段落標題 → 忽略、不動目前段落
            # （例外：shape 圖像單元頁的 <span class="role">標題</span> 是段落標題）
            # 2026-12-28 10:44 孝瓏：其他曲目「只要顯示作品」→ shape 頁的 span.role
            #   沒有真正「標題」後面的曲目，空行後就不標（已有 shape_page 空行處理）
            if shape_page:
                _ = None
            if is_krb and lab == '標題' and big:
                cur = big + ' 標題'
                sub = None
                active = True
                continue
            # 2027-01-02 10:45 孝瓏：巧連智低年級版 DVD 的「標題」小標拿掉（曲目與可樂球時間小標保留）
            #   → 不再有「段名 標題」這種標記，DVD 的曲子一律標段名（大標＋小標）
            if is_buzz and lab == '標題':
                # 2027-01-02 12:5x 孝瓏：「Capers & Mayhem 曲目頁，像流言追追追 第01季 第02集（002） 致命可樂
                #   要標記『可樂溶解牙齒？ 實驗 Part I 標題、可樂加曼陀珠=可樂噴泉？ 標題、
                #   可樂溶解牙齒？ 實驗 Part II 標題』」
                #   → 流言追追追的 role「標題」曲 → 標記＝眼前大標（cur_big）＋「 標題」
                cur = ((html.unescape(cur_big).strip() + ' 標題') if cur_big else '標題')
                sub = None
                active = True
                continue
            if is_dog and lab == '標題' and big in ('狗狗WHY WHY', '狗狗從軍記'):
                # 2027-01-01 孝瓏：狗狗週記的「標題」曲 → 大標＋' 標題'（狗狗從軍記 標題／狗狗WHY WHY 標題）
                cur = big + ' 標題'
                sub = None
                active = True
                continue
            if lab == '標題' and learn_dvd_page:
                # 2026-12-28 11:23 孝瓏：巧連智學習版 DVD 頁的 role 標題 是「標題曲」本身
                #   → 標記＝單位大標（data-label，去數字）＋「 標題」，例
                #     「數的樂園 立體形狀變變變 標題」；多個單元用「、」串（section_map 已併）
                cur = ((html.unescape(cur_big).strip() + ' 標題') if cur_big else '標題')
                sub = None
                active = True
                continue
            if lab == '下段預告' and is_fun_easy:
                # 2026-12-27 20:42 孝瓏：「不是，是要標記，但是只標自己，像片頭尾曲」
                #   → FUN輕鬆 集數頁的 ↓段預告 要標、但不吃大標（只寫「下段預告」）
                cur = '下段預告'
                sub = None
                active = True
                continue
            if lab and (lab not in ROLE_SKIP or ((shape_page or wow_page or seaweed_page) and lab == '標題')
                        or (tidatu_page and lab == '說明')):
                # 2026-12-28 21:20 孝瓏（Spectacular → 滴答兔與小勇士 海盜船）：
                #   「不是寫三次，是作品寫一次，像：海盜船（第一關 大力水手 說明、第二關 …）」
                #   → 滴答兔頁的 role「說明」要帶眼前那個 unit 大標（第一關 大力水手 說明），
                #     不是光禿禿的「說明」。大標在 cur_big（單位 data-label，去數字）。
                if tidatu_page and lab == '說明' and cur_big:
                    cur = (html.unescape(cur_big).strip() + ' 說明')
                else:
                    cur = lab
                sub = None
                active = True
        elif m.group(5) is not None:
            wl = os.path.normpath(urllib.parse.unquote(m.group(5)))
            if cur is None or not active:
                continue
            # 2026-12-27：作文探險隊 CD 的第 1 段（＝含片頭曲的那段）→ 標記寫段落名
            # （不寫「片頭曲」；片頭曲只在整集共用時才寫，如片尾曲那種）
            # 孝瓏 11:53：「數字不用寫，應該是『（來寫日記吧！）』」→ 第 1 段的段落名
            #   去掉開頭的單元編號（「1 來寫日記吧！」→「來寫日記吧！」）
            if in_first and first_label and cur in ('片頭曲',):
                lab = first_label
            else:
                lab = cur + ' ' + sub if sub else cur
            # 2026-12-27 12:11 孝瓏（巧連智成長版截圖）：「標記裡不需要加數字」
            #   → 段落標記一律去掉開頭的單元編號（「6 文字好好玩 手」→「文字好好玩 手」、
            #     「2 巧虎生活日記 少數服從多數」→「巧虎生活日記 少數服從多數」）
            if is_benesse_dvd:
                lab = re.sub(r'^\d+\s*', '', lab).strip() or lab
            if champion and not champion_ok(cur) and not keep_label_track(wl):
                continue        # 大頭小狀元／YOYO小狀元：只有白名單段落／人物段才標段落名
            out.setdefault(wl, []).append(lab)
            last_lab = lab
    if no_seg_label and NO_SEG_PAGE in _p:
        # 2026-12-27 16:36 孝瓏：「『唱遊麵線 分享最歡樂』請改成『手工麵線』，
        #   At Play 和 Let's Groove 曲目頁標記也要改成『手工麵線』」
        #   → 嘻遊記 S15/EP13：只有「手工麵線」段落標記（At Play／Let's Groove），
        #     其他（片頭曲、空行後普通段落 = Turn On To／Baby Bossa／Breakfast Party）不標
        # 2026-12-27 16:49 孝瓏：「Tommy Tortoise 和 Cat And Mouse 曲目頁要標記『青草巷』」
        # 2026-12-27 18:05 孝瓏：「Mambo Jive 曲目頁 YOYO嘻遊記 第15季 第13集 沒標記下段預告」
        #   → 下段預告 也列入 EP13 白名單（EP13 的其他段落仍不標）
        return {k: ([lab] if lab in ('手工麵線', '青草巷', '下段預告', '兒童博物館', '永福橋下公園') else []) for k, labs in out.items() for lab in [labs[0] if labs else '']}
    return out


# ── 1. 掃作品頁：建立 track → [usage records] ──────────────
def build_usages(track_ids):
    """
    回傳 { track_rel: [ {work: work_rel, title: str, artist: str, album: str, url: str, raw: str, lbl: str}, … ] }
    只收「四項全符」的列（曲名/作者/專輯/連結都對得上該曲目頁）
    """
    use = defaultdict(list)
    for f in sorted(glob.glob(WORK_GLOB, recursive=True)):
        f = os.path.normpath(f)
        h = open(f, encoding='utf-8', errors='ignore').read()
        if 'data-wl="' not in h:
            continue
        secs = section_map(h, f)
        for m in WLNAME_RE.finditer(h):
            wl = os.path.normpath(urllib.parse.unquote(m.group(1)))
            tp = wl if wl.endswith('.html') else wl + '/index.html'
            tp = canon_track(tp)
            ident = track_ids.get(tp)
            if not ident:
                continue
            text = litxt(m.group(2))                       # 曲名 - 作者
            lbl_raw = m.group(3) or ''
            if ' - ' in text:
                tn, ar = text.split(' - ', 1)
            else:
                tn, ar = text, ''
            h1, artist, album = ident
            # 曲名本身含 ' - '（例：Silent Running - Chase）→ 整串直接比「曲名 - 作者」
            if norm_cmp(text) == norm_cmp(h1 + ' - ' + artist):
                tn, ar = h1, artist
            _tn_full = tn
            tn = re.sub(r'\s*[\(\（][^\)\）]*(?:mix|sec|sting|vocal|edit|short|long|loop|underscore|\d+\s*sec)[^\)\）]*[\)\）]\s*$', '', tn, flags=re.I).strip() or tn
            # 四項比對（連結已由 data-wl 通過；曲名/作者/專題 lbl）
            # 2026-12-27：作品頁常把「Serene Times No. 1」寫成「Serene Times」（省略編號）
            #   → 允許「曲目頁標題 = 作品頁曲名 + 編號（No. N / N）」的寫法（只允許少了編號這一段）
            _h1_full = h1
            h1 = re.sub(r'\s*[\(\（][^\)\）]*(?:mix|sec|sting|vocal|edit|short|long|loop|underscore|\d+\s*sec)[^\)\）]*[\)\）]\s*$', '', h1, flags=re.I).strip() or h1
            if norm_cmp(tn) != norm_cmp(h1):
                n1 = norm_cmp(h1)
                n2 = norm_cmp(tn)
                ok = False
                if n1.startswith(n2) and len(n1) > len(n2):
                    tail = n1[len(n2):]
                    if re.fullmatch(r'(?:no)?\d+', tail):
                        ok = True

                if not ok:
                    # 作品頁曲名省略版本後綴（(Full Mix) / (30 Sec) / (Sting) …）
                    t2 = re.sub(r'\s*[\(\（][^\)\）]*(?:mix|sec|sting|vocal|edit|short|long|loop|underscore|60|30|20|15|10)[^\)\）]*[\)\）]\s*$', '', tn, flags=re.I)
                    if norm_cmp(t2) == norm_cmp(h1):
                        ok = True
                if not ok:
                    continue
            if norm_cmp(ar) != norm_cmp(artist):
                # 2027-01-01 22:50 孝瓏：大頭小狀元 S1 EP02「Dancing Dianne - Joey Johnson」
                #   要連 SCD/578/Dancing-Dianne，但曲目頁 albumartist 是整張的作曲群
                #   （Craig Jacquart & Joey Johnson & … 6 人）→ 作品頁只寫其中一位
                #   → 允許「作品頁作者 = 曲目頁作者群裡的其中一位（或子集）」才算同一首
                _as = set(x.strip() for x in re.split(r'\s*(?:&|,|、|／|/)\s*', artist) if x.strip())
                _ar = set(x.strip() for x in re.split(r'\s*(?:&|,|、|／|/)\s*', ar) if x.strip())
                if not (_ar and _ar <= _as):
                    continue
            if lbl_raw:
                # 2026-12-27：DD-1／DD-3／SCD-578 曲目頁麵包屑只寫編號（「DD-3」），
                # 作品頁標籤寫 lib-index 全名（「DD-3 Volume 3」）→ 允許「一方是另一方前綴」
                # 的比對（前綴短且以編號結尾才算，避免誤配）
                na, nb = norm_album(strip_lbl(lbl_raw)), norm_album(album)
                if na != nb:
                    short, long_ = (na, nb) if len(na) < len(nb) else (nb, na)
                    ok_alb = bool(short) and long_.startswith(short) and re.search(r'\d$', short)
                    if not ok_alb:
                        continue
            wl_key = os.path.normpath(urllib.parse.unquote(m.group(1)))
            labs = secs.get(wl_key) or []
            use[tp].append({
                'work': f,
                'url': abs_url(tp),
                'label': lbl_raw,      # 專輯括號（作品頁的）→ 不使用；只做紀錄
                # 2026-12-27：空行後的曲目（section_map 不再給段落名）→ lbl 為空
                #   → 既有曲目頁那列的（段落）括號要拿掉（不能留舊標記）
                # 同一首在該頁出現多次（例：片頭曲＋片尾曲）→ 用「、」串起來（去重、照頁面順序）
                'lbl': '、'.join([x for i2, x in enumerate(labs) if x not in labs[:i2]]),
            })
            if '/狗狗週記/' in f.replace(os.sep, '/'):
                _l = use[tp][-1]['lbl']
                _parts = _l.split('、') if _l else []
                # 2027-01-01 22:00 孝瓏：「Toccata Singers 曲目頁狗狗週記要標記
                #   『片頭曲、狗狗WHY WHY 標題』」→ 片頭曲／片尾曲只擠掉「同類的
                #   其他段落名」（整集共用那段），同曲另有單曲級的標記（如 狗狗WHY WHY 標題）
                #   要留著一起列，例：「片頭曲、狗狗WHY WHY 標題」。
                _keep = []
                for _x in _parts:
                    if _x in ('片頭曲', '片尾曲'):
                        if _x not in _keep:
                            _keep.append(_x)
                    elif _x not in _keep:
                        _keep.append(_x)
                if _keep:
                    use[tp][-1]['lbl'] = '、'.join(_keep)
    return use


# ── 2. 讀曲目頁的「使用作品」清單 ────────────────────────────
UL_RE = re.compile(r'(<ul class="entries">)((?:(?!</ul>).)*)(</ul>)', re.S)
LI_RE = re.compile(r'<li[^>]*>(?:(?!</li>).)*?</li>', re.S)


def usage_entries(h, page):
    """曲目頁 → [(li_text_inner_full, target_rel)] 只回站內作品頁（music/company/…）"""
    out = []
    for m in UL_RE.finditer(h):
        for lm in LI_RE.finditer(m.group(2)):
            frag = lm.group(0)
            am = re.search(r'<a href="([^"]+)"', frag)
            if not am:
                continue
            tgt = norm_href(am.group(1), page)
            if not tgt or '/company/' not in tgt:
                continue
            out.append((frag, tgt))
    return out


# ── 3. 同曲別名組（同 data-src 的曲目頁 → 同一首歌的兩三頁） ────────────
SRC_RE = re.compile(r'data-src="([^"]+)"')


def src_of(h):
    m = SRC_RE.search(h)
    return m.group(1) if m else ''


# ── 3b. 主流程 ───────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--show')
    ap.add_argument('--limit-diff', type=int, default=30)
    a = ap.parse_args()
    apply_ = a.apply

    # 曲目頁身份表
    track_ids = {}
    track_files = {}
    for f in glob.glob(TRACK_GLOB, recursive=True):
        f = os.path.normpath(f)
        h = open(f, encoding='utf-8', errors='ignore').read()
        if 'class="albumhero"' in h or 'class="albumartist"' not in h:
            continue
        ident = track_identity(f)
        if ident:
            track_ids[f] = ident
            track_files[f] = f

    use = build_usages(track_ids)

    alias_groups = {}
    for f in track_ids:
        try:
            hh = open(f, encoding='utf-8', errors='ignore').read()
        except Exception:
            continue
        sr = src_of(hh)
        if sr:
            alias_groups.setdefault(sr, []).append(f)

    # 原始 data-wl 對照（不看四項內容）：work → {track files}。給「別名頁」保護用。
    raw_ref = defaultdict(set)
    for f in glob.glob(WORK_GLOB, recursive=True):
        hh = open(f, encoding='utf-8', errors='ignore').read()
        for mm in WL_RE.finditer(hh):
            wl = os.path.normpath(urllib.parse.unquote(mm.group(1)))
            tp = wl if wl.endswith('.html') else wl + '/index.html'
            tp = canon_track(tp)
            if tp in track_ids:
                raw_ref[os.path.normpath(f)].add(tp)

    add_pages = 0
    add_rows = 0
    del_pages = 0
    del_rows = 0
    rel_pages = 0
    rel_rows = 0
    changed = []

    for p in sorted(track_ids):
        if a.show and a.show not in p:
            continue
        h = open(p, encoding='utf-8', errors='ignore').read()
        # 裸 <li>（沒有 ul.entries）→ 先把現有 li 群包 ul，再談比對（避免把已有的列當缺）
        if not UL_RE.search(h):
            mstart = re.search(r'<li[\s>]', h)
            if mstart:
                mend = h.rfind('</li>')
                if mend > mstart.start():
                    grp = h[mstart.start():mend + 5]
                    h = h[:mstart.start()] + '<ul class="entries">' + grp + '</ul>' + h[mend + 5:]
        cur = usage_entries(h, p)
        exp = use.get(p, [])
        exp_targets = set(e['work'] for e in exp)
        cur_targets = set(t for _, t in cur)

        # 同曲別名組（同 YT／同來源）→ 這些頁共用同一首歌的使用作品
        alias_targets = set(exp_targets)
        for q in alias_groups.get(src_of(h), ()):
            if q == p:
                continue
            alias_targets |= set(e['work'] for e in use.get(q, []))
        # 別名頁保護：若本頁有別名頁（同 YT）→ 任何「作品頁有這首歌的 data-wl」都不刪
        # （即使曲名/作者/專輯字面不同，如 'Steven Shapiro' vs 'Steven Marc Shapiro'）
        grp = set(alias_groups.get(src_of(h), ())) - {p}
        alias_works = set()
        for wk, trks in raw_ref.items():
            if trks & grp:            # 該作品頁有引用別名頁的這首歌
                alias_works.add(wk)
        # 只刪「連同別名頁都沒有任何作品頁引用」的列（防誤刪別名頁）
        dels = sorted(t for t in (cur_targets - exp_targets) if t not in alias_targets)
        if alias_works:
            # 有別名頁 → 只刪「別名頁也沒有任何 data-wl 引用」的列（用寬鬆比對：作品頁只要有這首歌的 data-wl）
            dels = [t for t in dels if t not in alias_works]
        adds = sorted(exp_targets - cur_targets)

        # 2026-12-28 21:20 孝瓏：「不是寫三次，是作品寫一次，像：
        #   水果冰淇淋 滴答兔與小勇士 海盜船（第一關 大力水手 說明、第二關 彩虹島歷險 說明、第三關 登上海盜船 說明）」
        #   → 同一作品（同一 target）在頁上只留一列；多段時把標記用「、」串起來。
        #   舊資料（例 Spectacular 三列）→ 併成第一列、其餘刪掉，第一列標記＝全部段落串起來。
        dup_dels = []          # [(frag, tgt)] 重複列（非第一列）
        merged_lbl = {}        # tgt → '、'.join(全部段落)
        if not adds:
            seen_t = {}
            for frag, tgt in cur:
                seen_t.setdefault(tgt, []).append(frag)
            for tgt, frags in seen_t.items():
                if tgt in dels or len(frags) < 2:
                    continue
                for f2 in frags[1:]:
                    dup_dels.append((f2, tgt))

        # 排序基準：同一個 work 只補一筆（作品頁同一首用兩次也是只列一筆）
        # 2026-12-27：C. 改標記 —— 列已存在但段落標記要重算（空行後的曲目 → 拿掉括號；
        #   多段時把各段用「、」串起來）。不改文字/連結，只改 span.lbl
        relabel = []
        if not adds:
            by_work = {}
            for e in exp:
                by_work.setdefault(e['work'], e)
            # 重複列（同 target 第 2 列以後）→ 用出現次序判斷要跳過哪幾列
            # （三列內容一字不差時用 frag 比會全部命中 → 一列都不改）
            _dup_skip = {}
            for f2, t2 in dup_dels:
                _dup_skip.setdefault(t2, []).append(f2)
            for frag, tgt in cur:
                if tgt in dels:
                    continue
                if _dup_skip.get(tgt):
                    _dup_skip[tgt].pop(0)
                    continue
                rec = by_work.get(tgt)
                if not rec:
                    continue
                want_parts = []
                _seen_l = set()
                _seen2 = set()
                for e2 in exp:
                    if e2['work'] == tgt:
                        l2 = (e2.get('lbl') or '').strip()
                        # 2026-12-28 21:20 孝瓏：「不是寫三次，是作品寫一次，像：
                        #   （第一關 大力水手 說明、第二關 彩虹島歷險 說明、第三關 登上海盜船 說明）」
                        #   → 同一作品的多段（lbl 已是「A、B、C」整串）再拆開用「、」串起來去重。
                        for l in (l2.split('、') if l2 else []):
                            l = l.strip()
                            if l and l not in _seen_l:
                                _seen_l.add(l)
                                want_parts.append(l)
                want = '、'.join(want_parts)
                # 括號可能有兩種寫法：正常 </span> 結尾，或舊資料漏了 </span>（「（…）</li>」）
                gm = re.search(r'<span class="lbl">（(.*?)）(?:</span>|(?=</li>))', frag)
                got = gm.group(1) if gm else ''
                # <wbr/> 是排版用；比較時當沒有（原本寫「片頭曲、<wbr/>片尾曲」→ 不用改）
                # &amp;#x27; 等 HTML 實體 → 還原後再比（原本寫「Let&#x27;s」，正確內容是同一個字串）
                got_cmp = html.unescape(got).replace('<wbr/>', '')
                want_cmp = html.unescape(want)
                # 頁上是「片頭曲、<wbr/>片尾曲」這種多段寫法 → 只要內容相同就不重排
                if got_cmp and sorted(got_cmp.split('、')) == sorted(want_cmp.split('、')):
                    continue
                if got_cmp != want_cmp:
                    relabel.append((frag, tgt, got, want))
        if not adds and not dels and not relabel and not dup_dels:
            continue

        changed.append((p, adds, dels, relabel))
        add_pages += 1
        add_rows += len(adds)
        del_pages += 1
        del_rows += len(dels)
        rel_pages += 1 if relabel else 0
        rel_rows += len(relabel)

        if a.show or (a.check and len(changed) <= a.limit_diff):
            print('──', p)
            for x in adds:
                print('   ＋', x)
            for x in dels:
                print('   ✖', x)
            for frag, tgt, got, want in relabel:
                print('   ✎', tgt.split('/')[-2], repr(got), '→', repr(want))

        if apply_:
            newh = h
            # A. 刪（先刪，再補；避免 index 位移）
            for frag, tgt in cur:
                if tgt in dels:
                    # 只刪一次（同 target 多列 → 只留一列；此處一律刪掉重複）
                    newh = newh.replace(frag, '', 1)
            # A2. 同作品重複列 → 只留第一列（孝瓏 12-28：作品寫一次，多段用「、」串）
            #    ⚠️ 三列 HTML 一字不差時 replace(frag) 會刪到第一列 →
            #    用「依出現次序找第 n 筆」定位，跳過第一列再刪。
            for tgt in sorted(set(t for _f, t in dup_dels)):
                n_dup = sum(1 for _f, t in dup_dels if t == tgt)
                frags_t = [f for f, t in cur if t == tgt]
                if len(set(frags_t)) == 1 and frags_t:
                    # 內容完全一樣：從第 2 筆起刪
                    base = frags_t[0]
                    n_total = len(frags_t)
                    # 找到第一列的位置 → 之後的取代
                    first_at = newh.find(base)
                    if first_at >= 0:
                        tail = newh[first_at + len(base):]
                        tail = tail.replace(base, '', n_dup)
                        newh = newh[:first_at + len(base)] + tail
                    continue
                for idd, (f2, t2) in enumerate(dup_dels):
                    if t2 == tgt:
                        newh = newh.replace(f2, '', 1)
            # C. 改段落標記（重算）→ 只碰 span.lbl
            for frag, tgt, got, want in relabel:
                nf = frag
                if want:
                    if '<span class="lbl">' in frag:
                        if re.search(r'<span class="lbl">（.*?）</span>', frag):
                            nf = re.sub(r'<span class="lbl">（.*?）</span>', lambda _m: '<span class="lbl">（%s）</span>' % html.escape(want), frag, count=1)
                        else:
                            # 舊資料漏 </span> → 順手補上
                            nf = re.sub(r'<span class="lbl">（.*?）(?:</span>|(?=</li>))',
                                        lambda _m: '<span class="lbl">（%s）</span>' % html.escape(want), frag, count=1)
                    else:
                        nf = re.sub(r'(</a>)', r'\1<span class="lbl">（%s）</span>' % html.escape(want), frag, count=1)
                else:
                    if re.search(r'<span class="lbl">（.*?）</span>', frag):
                        nf = re.sub(r'\s*<span class="lbl">（.*?）</span>', '', frag, count=1)
                    else:
                        nf = re.sub(r'\s*<span class="lbl">（.*?）(?:</span>|(?=</li>))', '', frag, count=1)
                if nf != frag:
                    newh = newh.replace(frag, nf, 1)
            # B. 補：組 <li>，文字 = 作品頁 h1
            last_li = None
            m = None
            last = None
            if adds:
                # 空狀態頁（沒有 ul.entries）→ 先補 ul + 拿掉「尚未發現使用作品」
                if not UL_RE.search(newh):
                    empty_re = re.compile(
                        r'<p class="muted has-no-use">[^<]*</p>', re.S)
                    if empty_re.search(newh):
                        newh = empty_re.sub('<ul class="entries"></ul>', newh, 1)
                # 貼在第一個 ul.entries 裡的最後一筆（同一 ul 內）
                mm = list(UL_RE.finditer(newh))
                if mm:
                    m = mm[0]
                    body = m.group(2)
                    lis = list(LI_RE.finditer(body))
                    ins = ''
                    by_work = {}
                    for e in exp:
                        by_work.setdefault(e['work'], e)
                    for w in adds:
                        wrel = w[:-len('index.html')] if w.endswith('/index.html') else w
                        wh = open(os.path.join(ROOT, wrel + 'index.html'), encoding='utf-8', errors='ignore').read()
                        hh1 = H1_RE.search(wh)
                        title = litxt(hh1.group(1)) if hh1 else ''
                        url = abs_url(w)
                        lbl = (by_work.get(w, {}).get('lbl') or '').strip()
                        li = '<li><a href="%s">%s</a>' % (url, html.escape(title))
                        if lbl and lbl not in ('片頭曲', '片尾曲'):
                            li += '<span class="lbl">（%s）</span>' % html.escape(lbl)
                        elif lbl in ('片頭曲', '片尾曲'):
                            li += '<span class="lbl">（%s）</span>' % lbl
                        li += '</li>\n'
                        ins += li
                    if lis:
                        pos = lis[-1].end()
                        nb = body[:pos] + '\n' + ins.rstrip('\n') + body[pos:]
                    else:
                        nb = ins + body
                    newh = newh[:m.start(2)] + nb + newh[m.end(2):]
            if newh != h:
                if safe_write:
                    # 本來就刻意刪 li → 放寬 li 容差；縮小比例依實際刪除量估算（留 15% 邊際）
                    ratio = max(0.30, len(newh) / max(1, len(h)) * 0.85)
                    safe_write(p, newh, min_ratio=ratio, tag_tolerance=0.0)
                else:
                    open(p, 'w', encoding='utf-8').write(newh)

    print('頁面要改：%d（補 %d 筆／刪 %d 筆／改標記 %d 頁 %d 筆）' % (add_pages, add_rows, del_rows, rel_pages, rel_rows))
    if a.check and changed:
        sys.exit(1)


if __name__ == '__main__':
    main()
