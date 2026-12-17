#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""檢查曲目頁「使用作品」的（段落 哥哥姐姐）標記是否正確。

判定依據（2026-12-09 孝瓏定案）：
  作品頁的排版順序裡，「故事標題 unit」之後、遇到下一個「哥哥姐姐 unit」之前的曲目 = 故事片段
  緊接在「哥哥姐姐 unit」之後的曲目 = 哥哥姐姐片段
  → 曲目頁標記應為（故事名）        ← 故事片段（不加哥哥姐姐）
              或（故事名 哥哥姐姐） ← 哥哥姐姐片段

用法：
  python3 bin/check_ggjj_labels.py            # 只報告
  python3 bin/check_ggjj_labels.py --apply    # 直接修
"""
import os, re, sys, json, urllib.parse
from collections import defaultdict

DEBUG = False
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(BASE, 'library-music-lab')
EPDIR = os.path.join(ROOT, 'yoyotv', 'yoyo童話世界')

UNIT_RE = re.compile(r'<div class="unit([^"]*)"[^>]*>([^<]*)</div>|<li([^>]*)>(.*?)</li>', re.S)


def parse_episode(path):
    """回傳 [(kind, text)]，kind = unit/blank/track"""
    s = open(path, encoding='utf-8').read()
    out = []
    for m in UNIT_RE.finditer(s):
        if m.group(1) is not None:
            cls = m.group(1).strip()
            label = m.group(2).strip()
            out.append(('unit', label, cls))
        else:
            attrs, inner = m.group(3), m.group(4)
            if 'blankline' in attrs or inner.strip() == '&nbsp;':
                out.append(('blank', '', ''))
            else:
                t = re.search(r'>([^<]+)</a>', inner)
                name = t.group(1) if t else ''
                name = re.sub(r'\s+-\s+.*$', '', name).strip()
                name = name.replace('&amp;', '&')
                if name:
                    out.append(('track', name, ''))
    return out


def episode_facts(tokens):
    """回傳 {曲名: set(段落類型)}，段落類型 = 'story' 或 'ggjj'，以及故事名對照"""
    facts = defaultdict(set)
    story_for = {}
    cur_story = None
    after_ggjj = False
    seen_blank = False
    for tok in tokens:
        if tok[0] == 'unit':
            label, cls = tok[1], tok[2]
            if 'sm' in cls.split() and label == '哥哥姐姐':
                after_ggjj = True
                seen_blank = False
            elif 'ad' in cls.split():
                pass  # 廣告後片段：不改變當前故事
            else:
                cur_story = label
                after_ggjj = False
                seen_blank = False
        elif tok[0] == 'track':
            name = tok[1]
            # 2026-12-09 孝瓏：第一次空行之後才是故事開始（「故事標題→哥哥姐姐框→空行→故事曲目」）
            if after_ggjj:
                facts[name].add('ggjj')
                if cur_story:
                    story_for.setdefault(name, set()).add(cur_story)
            elif cur_story:
                facts[name].add('story' if seen_blank else 'intro')
                story_for.setdefault(name, set()).add(cur_story)
        elif tok[0] == 'blank':
            if after_ggjj:
                after_ggjj = False
                seen_blank = True
    return facts, story_for


def main():
    global DEBUG
    DEBUG = '--debug' in sys.argv
    apply = '--apply' in sys.argv
    episodes = []
    for name in sorted(os.listdir(EPDIR)):
        ep_dir = os.path.join(EPDIR, name)
        idx = os.path.join(ep_dir, 'index.html')
        if not os.path.isdir(ep_dir) or not os.path.exists(idx):
            continue
        m = re.match(r'(yoyo童話世界)-第(\d+)集', name)
        if not m:
            continue
        tokens = parse_episode(idx)
        facts, story_for = episode_facts(tokens)
        episodes.append({'dir': name, 'ep': int(m.group(2)), 'facts': facts, 'stories': story_for})

    print(f'童話世界集數：{len(episodes)}')
    # 只處理「故事片段」的判定：某曲在該集只有 story 用途，卻在曲目頁標了哥哥姐姐
    # 建立 集數 -> 曲名 -> (type)
    changes = []
    trackpages = os.path.join(ROOT, '圖書館音樂')
    lbl_re = re.compile(r'<span class="lbl">（([^）]*)）</span>')

    for dirpath, _, files in os.walk(trackpages):
        if 'index.html' not in files:
            continue
        p = os.path.join(dirpath, 'index.html')
        s = open(p, encoding='utf-8').read()
        if '童話世界 第' not in s or '哥哥姐姐' not in s:
            continue
        # 找每一個使用作品 li
        for li in re.finditer(r'<li><a href="(/Knowledge-platform.com/[^"]*)">([^<]*)</a><span class="lbl">（([^）]*)）</span></li>', s):
            href, title, lbl = li.group(1), li.group(2), li.group(3)
            if '童話世界 第' not in title:
                continue
            mm = re.search(r'第(\d+)集', title)
            if not mm:
                continue
            ep = int(mm.group(1))
            if '哥哥姐姐' not in lbl:
                continue
            story = lbl.replace('哥哥姐姐', '').strip().rstrip('／、').strip()
            # 找曲名：從 li 前面的上一個 <a ...>曲名 - 作者</a>
            prev = s[:li.start()]
            # 曲名：往上看最近一個「曲目頁標題」或 h1 內的曲名（頁面本身的曲名）
            tnames = re.findall(r'<h1[^>]*>\s*<a[^>]*>([^<]+)</a>|<h1[^>]*>([^<]+)</h1>', prev)
            tname = None
            if tnames:
                tname = (tnames[-1][0] or tnames[-1][1]).strip()
            if not tname:
                tnames2 = re.findall(r'<li><a href="https?://[^"]*"[^>]*>([^<]+)</a>', prev)
                if tnames2:
                    tname = re.sub(r'\s+-\s+.*$', '', tnames2[-1])
            if not tname:
                continue
            tname = tname.replace('&amp;', '&').strip()
            # 查該集事實
            hit = next((e for e in episodes if e['ep'] == ep), None)
            if not hit:
                continue
            types = hit['facts'].get(tname, set())
            if types == {'story'}:
                changes.append((p, tname, ep, lbl, story))
            DEBUG and print('DBG', tname, ep, lbl, types)

    print(f'需修正：{len(changes)} 筆')
    for c in changes[:40]:
        print(' -', os.path.relpath(c[0], ROOT), '|', c[1], '| 第%d集' % c[2], '|', c[3], '→', '（%s）' % c[4])
    if not apply:
        return
    sys.path.insert(0, os.path.join(BASE, 'bin'))
    from safe_html import safe_write
    byfile = defaultdict(list)
    for c in changes:
        byfile[c[0]].append(c)
    n = 0
    for p, items in byfile.items():
        s = open(p, encoding='utf-8').read()
        for _, tname, ep, lbl, story in items:
            old = f'<span class="lbl">（{lbl}）</span>'
            new = f'<span class="lbl">（{story}）</span>'
            if s.count(old) >= 1:
                s = s.replace(old, new, 1)
                n += 1
        safe_write(p, s)
    print(f'已修正 {n} 筆，{len(byfile)} 個檔案')


if __name__ == '__main__':
    main()
