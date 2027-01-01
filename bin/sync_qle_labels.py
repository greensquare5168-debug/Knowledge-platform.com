#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_qle_labels.py — 巧連智 光碟（可樂球光碟／互動遊戲學習光碟）曲目頁「使用作品」段落標記同步器

孝瓏 2026-12-16 19:44：「曲目頁中可樂球光碟的這些標記也要連動」
（規則與童話世界同步器 sync_tonghua_labels.py 同一個精神：以「作品頁實際排版」為唯一依據，不人工逐筆）

標記組成（照作品頁的 div.unit[data-label] 階層）：
  1. 大單元 = 最近一個「大框」（div.unit 非 .sm）的 data-label，例：第五堂課 真實瀑布的秘密 / 森林ABC / 海洋 / 天界 / 冥界
  2. 小單元 = 之後出現的「小框」（div.unit.sm）data-label（例 學習1 / 遊戲2 / 過關畫面 / 密碼輸入）
     → 標記 = 「大單元 小單元」（空白分隔）；沒有小框時只寫大單元
  3. 若大單元本身已含結尾的「過關畫面」（例 data-label="天界 過關畫面"）→ 直接用該 data-label，不再疊小單元
  4. 片頭曲／片尾曲 → 標「片頭曲」／「片尾曲」
  5. 同一首歌在一頁出現多次 → 全部列出、用「、」分隔、照頁面出現次序（重複者只留一次）
  6. 只改「指向巧連智作品頁」的 <li>（href 開頭 /Knowledge-platform.com/…/巧連智/）；其他節目／外部連結不動
  7. 頁面解析：作品頁目錄（巧連智/**）→ 從 href 解析出對應作品頁（含 english-lesson 等子頁）

用法（在 網站demo2/ 下）：
    python3 bin/sync_qle_labels.py            # dry-run 預覽
    python3 bin/sync_qle_labels.py --apply     # 寫入（safe_write）
    python3 bin/sync_qle_labels.py --report    # 只統計

2026-12-27 孝瓏修正：QLE_DIR 原本指 music/巧連智（該目錄不存在）→ 改指 music/company/Benesse
（巧連智可樂球光碟實際位置 company/Benesse/Lower-Grade/Korasho-Disc/…）。
同時為了不一次改掉整個 Benesse 幾百頁：預設只處理「可樂球光碟 Korasho-Disc」與
「互動遊戲學習光碟 Interactive-Game-Learning-Disc」兩類（--only-disc 可關）。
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
QLE_DIR = os.path.join(SITE, 'company', 'Benesse')  # 巧連智可樂球光碟實際位置（2026-12-27）
LIB_DIR = os.path.join(SITE, 'library')

TOKEN = re.compile(
    r'<div class="blankline"'
    r'|<div class="unit([^"]*)"[^>]*?data-label="([^"]*)"[^>]*>([^<]*)</div>'
    r'|<span class="role">([^<]*)</span>'
    r'|>([^<>]+ - [^<>]+)</a><span class="lbl">'
)

# 標籤去掉開頭單元序號（例「2 故事奇幻隧道 真正的強者」→「故事奇幻隧道 真正的強者」）
SEQ_PREFIX = re.compile(r'^\d+\s+')
LI_RE = re.compile(r'<li[^>]*>(?:(?!</li>).)*?</li>', re.S)
# 2026-12-27 只處理光碟類（可樂球光碟／互動遊戲學習光碟）；其他 Benesse（雜誌、DVD、ABC Bubbles…）不動
# 2026-12-29 孝瓏：「Making Dough Figures 曲目頁 巧連智幼幼版 2008年02月號 巧虎歡樂城DVD 沒加標記」
# → 解除只處理光碟類的限制，整個 Benesse（含幼幼版DVD、低年級讀本、中年級寫作探險隊、ABC Bubbles…）
#   一律依作品頁 div.unit[data-label] 自動加段落標記（預設關閉 DISC_ONLY）
DISC_ONLY = ('Korasho-Disc', 'Interactive-Game-Learning-Disc')
ALLOW_DISC_ONLY = False
LBL_RE = re.compile(r'<span class="lbl">（[^<]*）(?:</span>)?')
LBL_TXT = re.compile(r'(<span class="lbl">)（[^<]*）(?:</span>)?')
# 曲名正規化：全形/半形括號統一後再比（避免「來學注音嘍！（一」這種截斷）
def _norm_name(x):
    # 全形括號 → 半形括號後再比、空白收斂、小寫
    x = x.replace('（', '(').replace('）', ')')
    return re.sub(r'\s+', ' ', x).strip().lower()
A_TXT = re.compile(r'>([^<>]+)</a>')


class Tok:
    __slots__ = ('kind', 'cls', 'label', 'name')

    def __init__(self, kind, cls='', label='', name=''):
        self.kind = kind
        self.cls = cls
        self.label = label
        self.name = name


def tokenize(h):
    """作品頁 → [Tok]（kind: big / sm / track / blank）"""
    out = []
    for m in TOKEN.finditer(h):
        if m.group(0).startswith('<div class="blankline"'):
            out.append(Tok('blank'))
        elif m.group(1) is not None:
            cls = ' ' + m.group(1)
            out.append(Tok('sm' if 'sm' in cls else 'big', cls=cls, label=m.group(2),
                           name=html.unescape(m.group(3) or '').strip()))
        elif m.group(4) is not None:
            out.append(Tok('role', label=html.unescape(m.group(4)).strip()))
        else:
            out.append(Tok('track', name=_norm_name(html.unescape(m.group(5)).split(' - ')[0])))
    return out


def build_plan(ep_dir):
    """作品頁 → {'big':.., 'sm':..} 序列 與 track→[標記]"""
    h = open(os.path.join(ep_dir, 'index.html'), encoding='utf-8').read()
    big = None
    sm = None
    labels = {}
    role = None
    force_solo = False
    for t in tokenize(h):
        if t.kind == 'blank':
            role = None
            continue
        if t.kind == 'role':
            role = t.label
            continue
        if t.kind == 'big':
            # 大框：若 label 本身已含「過關畫面」結尾（例「天界 過關畫面」）→ 直接當完整標記
            big = html.unescape(SEQ_PREFIX.sub('', t.label)).strip()
            sm = None
            force_solo = False
        elif t.kind == 'sm':
            vis = t.name or ''
            base = html.unescape(SEQ_PREFIX.sub('', t.label)).strip()
            # 顯示文字若比 data-label 完整（例：顯示「記憶急轉彎 遊戲1」、data-label「遊戲1」）→ 用顯示文字
            sm = vis if (vis and len(vis) > len(base) and vis != base) else base
            # 2026-12-27 孝瓏規則：大過關畫面是「整個遊戲」的 → 不加前面的小標／大標
            # （大過關畫面屬於整個遊戲，不是某堂課：巧連智 201209 的「第七堂課 畢業訓練 大過關畫面」
            #  應只寫「大過關畫面」；但若 base 本身已含單元名如「天界 過關畫面」→ 保留原樣）
            if '大過關畫面' in sm:
                sm = '大過關畫面'
                big = None
                force_solo = True
            elif sm in ('引導',):
                # 2026-12-27 15:10 孝瓏：「引導和主畫面也是整個遊戲的，跟大過關畫面一樣」
                # 2026-12-28 10:44 孝瓏：「除了片頭曲、引導、大過關畫面標註自己，
                #   其他大標加小標」→ 「主畫面」收回例外，要吃大標（公益任務 主畫面）
                big = None
                force_solo = True
            else:
                force_solo = False
        else:  # track
            if big is None and sm is None:
                continue
            if force_solo:
                lab = sm
            elif big and big.endswith('過關畫面'):
                lab = big
            elif big and sm:
                if sm == big or sm.startswith(big + ' ') or sm.endswith(' ' + big):
                    lab = sm
                elif sm.startswith(big):
                    lab = sm
                else:
                    lab = big + ' ' + sm
            else:
                lab = big or sm
            if role:
                if lab:
                    lab = lab + ' ' + role
                else:
                    role = None
                    continue
                role = None
            labels.setdefault(t.name, [])
            if lab not in labels[t.name]:
                labels[t.name].append(lab)
    return labels


def build_plans(only=None):
    """走 巧連智/** 的作品頁（有 h1 的頁面），回傳 {abs_path: labels}"""
    plans = {}
    for p in glob.glob(os.path.join(QLE_DIR, '**', 'index.html'), recursive=True):
        if only and not any(k in p for k in only):
            continue
        h = open(p, encoding='utf-8').read()
        if '<div class="unit' not in h:
            continue
        # 只收「有曲目」的作品頁（至少有一個 .unit 標籤）
        if 'data-label=' not in h:
            continue
        # 2027-01-01 孝瓏：知識閱讀本CD（Knowledge-Reading-Book）有自己的同步規則（大標＋小標／標題／空行後只大標／
        #   片尾曲帶大標），由 sync_usage_from_works 的 is_krb 分支處理 → 本同步器不碰，否則會互相蓋掉。
        if 'Knowledge-Reading-Book' in p.replace(os.sep, '/') or 'Writing-Adventure-Team' in p.replace(os.sep, '/'):
            continue
        plans['music/' + os.path.relpath(p, SITE)] = build_plan(os.path.dirname(p))
    return plans


def rel_target(href):
    """href → 相對 SITE 的 index.html 路徑"""
    href = html.unescape(href).split('#')[0].split('?')[0]
    if href.startswith('/Knowledge-platform.com/'):
        p = href[len('/Knowledge-platform.com/'):]
    elif href.startswith('../../') or href.startswith('../'):
        p = None
    else:
        return None
    if p is None:
        return None
    p = urllib.parse.unquote(p).rstrip('/')
    return os.path.normpath(p) + '/index.html'


def process_page(path, plans, apply, report_only):
    h = open(path, encoding='utf-8').read()
    changed = 0
    diff = []
    unknown = []
    out = h
    # 曲目頁自己的曲名
    hm = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    if not hm:
        return 0, [], []
    tname = _norm_name(html.unescape(re.sub(r'<[^>]+>', '', hm.group(1))))
    new_h = h
    for m in LI_RE.finditer(h):
        li = m.group(0)
        if '巧連智' not in li:
            continue
        href_m = re.search(r'href="([^"]*)"', li)
        if not href_m:
            continue
        rel = rel_target(href_m.group(1))
        if ALLOW_DISC_ONLY and rel and not any(k in rel for k in DISC_ONLY):
            continue
        label = plans.get(rel) if rel else None
        if label is None:
            continue
        labs = label.get(tname)
        if not labs:
            continue
        want = '、'.join(labs)
        if (not want or want.isdigit() or want.startswith('/') or ' 標題' in want
                or '<' in want or len(want) > 120):
            continue
        cur_m = LBL_RE.search(li)
        cur = None
        if cur_m:
            cur = re.sub(r'^<span class="lbl">（|）(?:</span>)?$', '', cur_m.group(0))
        if cur == want:
            continue
        changed += 1
        diff.append((path, li, cur, want))
        if apply and not report_only:
            if cur_m:
                nli = li.replace(cur_m.group(0), '<span class="lbl">（%s）</span>' % want, 1)
            else:
                nli = re.sub(r'</a>(?!<span class="lbl">)',
                             '</a><span class="lbl">（%s）</span>' % want, li, count=1)
            new_h = new_h.replace(li, nli, 1)
    if apply and not report_only and changed:
        if safe_write:
            safe_write(path, new_h)
        else:
            open(path, 'w', encoding='utf-8').write(new_h)
    return changed, diff, unknown


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--all-benesse', action='store_true', help='不限光碟類，整個 Benesse 都處理')
    args = ap.parse_args()
    global ALLOW_DISC_ONLY
    if args.all_benesse:
        ALLOW_DISC_ONLY = False

    plans = build_plans()
    print('作品頁解析：%d 頁' % len(plans))
    # 只掃「曲目頁」：library/**/{專輯}/{曲目}/index.html（使用作品清單裡有巧連智連結者）
    files = []
    for f in glob.glob(os.path.join(LIB_DIR, '**', 'index.html'), recursive=True):
        try:
            h = open(f, encoding='utf-8').read()
        except Exception:
            continue
        if '巧連智' in h and 'class="lbl"' in h:
            files.append(f)
    total = 0
    tot_diff = []
    tot_unk = []
    nf = 0
    for f in files:
        ch, diff, unk = process_page(f, plans, args.apply, args.report)
        total += ch
        tot_diff += diff
        tot_unk += unk
        if ch or unk:
            nf += 1
    print('模式:', 'APPLY' if args.apply else 'DRY-RUN')
    print('需修改：%d 筆 / %d 頁' % (total, nf))
    if tot_diff and not args.report:
        for d in tot_diff[:40]:
            print(' -', os.path.relpath(d[0], ROOT), '|', d[2], '→', d[3])
        if len(tot_diff) > 40:
            print('  … 還有 %d 筆' % (len(tot_diff) - 40))
    print('無法判定：%d' % len(tot_unk))


if __name__ == '__main__':
    main()
