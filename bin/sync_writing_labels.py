#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_writing_labels.py — 巧連智中年級版「作文探險隊 CD」曲目頁「使用作品」段落標記同步器
（孝瓏 2026-12-22 15:06 定案）

規則（以作品頁實際排版為唯一依據，不人工逐筆）：
  1. 段落標記 = 大單元 data-label（去掉開頭「N 」編號）＋ 小單元 data-label（div.unit.sm），
     空白分隔。例：作品頁「6 向古人學智慧 舉一反三」底下「佳句小思考」的曲目
     → 標記「向古人學智慧 舉一反三 佳句小思考」。
     （大單元結尾與小單元同名時不重複，如 sm「舉一反三」→ 不疊第二次）
  2. 第 1 個大單元的「第一首曲目」→ 標記再重複一次大單元標題
     （例 201401「1 瘋狂龍捲風」第一首 → 「瘋狂龍捲風 瘋狂龍捲風」）。
     孝瓏：「所有有作文探險隊第一曲目的曲目頁都要標記」。
  3. 片頭曲／片尾曲 → 標「片頭曲」／「片尾曲」。
  4. 同一首歌在同一集出現多次（不同段落）→ 用「、」連接，照頁面出現次序、重複者只留一次。
  5. 只改指向 Writing-Adventure-Team（作文探險隊）作品頁的 <li>；其他節目／外部連結不動。
  6. 對應方式：作品頁的曲目頁 data-wl 路徑（與曲目頁本身路徑一致）優先，其次用曲名。

用法（在 網站demo2/ 下）：
    python3 bin/sync_writing_labels.py              # dry-run（列出差異）
    python3 bin/sync_writing_labels.py --apply      # 寫入（走 safe_html）
    python3 bin/sync_writing_labels.py --report     # 只統計
"""
import argparse
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:  # pragma: no cover
    safe_write = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'music')
EP_DIR = os.path.join(SITE, 'company', 'Benesse', 'Middle-Grade', 'Writing-Adventure-Team')
LIB_DIR = os.path.join(SITE, 'library')
EP_PREFIX = '/Knowledge-platform.com/music/company/Benesse/Middle-Grade/Writing-Adventure-Team/'
HEAD_TAIL = ('片頭曲', '片尾曲')

# 作品頁 token：大單元/小單元/曲目（曲目抓 data-wl 路徑）
TOKEN = re.compile(
    r'<div class="unit(?P<cls>[^"]*)"[^>]*data-label="(?P<lab>[^"]*)"'
    r'|(?P<role><span class="role">[^<]*</span>)?<a [^>]*data-wl="music/library/(?P<wl>[^"]+)"[^>]*class="wlname">(?P<wlnm>[^<]+)</a>'
    r'|>(?P<plain>[^<>]+ - [^<>]+)</a>(?:</li>|<span class="lbl">)'
)


def _strip_ord(s):
    return re.sub(r'^\s*\d+\s+', '', s).strip()


def parse_ep(ep_path):
    """回傳 [ (曲目頁相對路徑 or None, 曲名, 段落標記) ] 依頁面順序"""
    h = open(ep_path, encoding='utf-8').read()
    big = ''
    small = ''
    first_big = None
    first_done = False
    title_seen = False
    out = []
    for m in TOKEN.finditer(h):
        if m.group('lab') is not None:
            cls = m.group('cls') or ''
            lab = _strip_ord(m.group('lab'))
            if 'sm' in cls:
                small = '' if lab == big else lab
            else:
                big, small = lab, ''
                if first_big is None:
                    first_big = lab
        else:
            wl = m.group('wl')
            name = html.unescape(m.group('wlnm') or m.group('plain') or '').strip()
            if not name:
                continue
            role = m.group('role') or ''
            if role:
                is_title = '標題' in role
            else:
                is_title = False
            if big in HEAD_TAIL:
                label = big
            elif small in HEAD_TAIL:
                label = small
            else:
                parts = [p for p in (big, small) if p]
                label = ' '.join(parts)
                if first_big is not None and not first_done:
                    # 孝瓏：第 1 個大單元的第一首「非片頭曲」→ 標記再寫一次大單元名
                    # （201401：Organ Grinder 是標題列，Leaping And Jumping 是第一首曲目）
                    if role and ('片頭' in role or is_title):
                        pass        # 片頭曲／標題列本身不算（201401 Organ Grinder）
                    else:
                        label = (label + ' ' + big).strip() if big else label
                        first_done = True
                if is_title:
                    title_seen = True
            out.append((wl, name, label))
    return out


def build_map():
    """(wl路徑 or 曲名) -> { ep_dir: [labels] }；回傳 (by_wl, by_name)"""
    by_wl, by_name = {}, {}
    for d in sorted(os.listdir(EP_DIR)):
        p = os.path.join(EP_DIR, d, 'index.html')
        if not os.path.isfile(p):
            continue
        for wl, name, label in parse_ep(p):
            short = re.sub(r'\s+-.*$', '', name).strip().lower()
            if wl:
                by_wl.setdefault(wl.lower(), {}).setdefault(d, [])
                if label not in by_wl[wl.lower()][d]:
                    by_wl[wl.lower()][d].append(label)
            by_name.setdefault(short, {}).setdefault(d, [])
            if label not in by_name[short][d]:
                by_name[short][d].append(label)
    return by_wl, by_name


def scan_lib():
    """曲目頁 → [(page, ep, wl, track_title)]"""
    hits = []
    for dp, ds, fs in os.walk(LIB_DIR):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if EP_PREFIX not in h:
            continue
        wl = ''
        wlm = re.search(r'data-wl="music/library/([^"]+)"', h)
        if wlm:
            wl = wlm.group(1).lower()
        h1 = re.search(r'<h1>([\s\S]*?)</h1>', h)
        tname = html.unescape(h1.group(1)).strip() if h1 else ''
        for mm in re.finditer(r'href="' + re.escape(EP_PREFIX) + r'([0-9]{6})/[^"]*"[^>]*>([^<>]+)</a>', h):
            ep = mm.group(1)
            if '使用公司' in mm.group(2):
                continue
            hits.append((p, ep, wl, tname))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--report', action='store_true')
    args = ap.parse_args()

    by_wl, by_name = build_map()
    hits = scan_lib()
    by_file, nomatch = {}, []
    for p, ep, wl, tname in hits:
        labels = by_wl.get(wl, {}).get(ep) if wl else None
        if not labels:
            labels = by_name.get(tname.lower(), {}).get(ep)
        if not labels:
            nomatch.append((p, ep, tname))
            continue
        by_file.setdefault(p, []).append((ep, tname, labels))

    if args.report:
        print('曲目頁含作文探險隊使用列：%d 頁' % len(by_file))
        print('查不到對應段落：%d 筆' % len(nomatch))
        for x in nomatch[:15]:
            print('  ', x[1], x[2], x[0].split('/')[-2])
        return

    changed = pages = 0
    for p, rows in by_file.items():
        h = open(p, encoding='utf-8', errors='ignore').read()
        h2 = h
        for ep, tname, labels in rows:
            want = '、'.join(labels)
            pat = re.compile(r'(href="' + re.escape(EP_PREFIX) + ep + r'/[^"]*"[^>]*>[^<>]*</a>)(?:<span class="lbl">[\s\S]*?</span>)?')
            m = pat.search(h2)
            if not m:
                continue
            newseg = '%s<span class="lbl">（%s）</span>' % (m.group(1), want)
            if m.group(0) != newseg:
                changed += 1
                print('  %s %s | %s' % (ep, tname, want))
            h2 = h2[:m.start()] + newseg + h2[m.end():]
        if h2 != h:
            pages += 1
            if args.apply:
                safe_write(p, h2)
    print('差異 %d 筆 / %d 頁' % (changed, pages))
    if nomatch:
        print('查不到段落（略過）%d 筆，前 10：' % len(nomatch))
        for x in nomatch[:10]:
            print('  ', x[1], x[2], x[0].split('/')[-2])


if __name__ == '__main__':
    main()
