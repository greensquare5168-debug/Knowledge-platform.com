#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_src_prefer_yt.py — 曲目頁「來源網站」優先順序同步器（孝瓏 2026-12-29 23:0x）

孝瓏原話：「加入同步器，曲目來源主要以yt為主，有yt用yt，沒有yt才用其他網站」

規則（只動曲目頁＝music/library/**/index.html）：
  1. 曲目頁有 YouTube 影片（.ytframe 或內含 youtube iframe）→ **來源一律 YT**
     - 視窗保留 / 換成 <div class="ytframe" data-src="https://www.youtube.com/embed/<vid>"></div>
     - 移除官網字卡 <div class="srccap">來源網站：… 前往網站 ↗</div>（有 YT 就不需要）
  2. 沒有 YT 的曲目頁 → 沿用原本來源網站視窗（srcframe/srcwin）不動
  3. 兩者都有 → YT 優先（官網視窗整塊移除）
  4. 只有 srccap＋winlink 卻沒有 YouTube → 不動（資料不足）

判定 YT 來源的順序（由強到弱）：
  a. 既有 <div class="ytframe" data-src="…youtube.com/embed/<vid>">
  b. <div class="ytframe"> 內 iframe src 指向 youtube
  c. 頁面其它位置出現的 youtube.com/embed/<vid> 或 youtube.com/watch?v=<vid>
  d. <a class="winlink" href="https://www.youtube.com/watch?v=<vid>">（使用者把官網連結改成 YT）
      → 由 adu 判定的 YT vid 為準，不從音檔猜

用法：
    python3 bin/sync_src_prefer_yt.py --check      # 只列出要改的頁（有 diff 就 exit 1）
    python3 bin/sync_src_prefer_yt.py --apply      # 寫入（走 safe_html）
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
try:
    from safe_html import safe_write
except Exception:  # pragma: no cover
    safe_write = None

YT_EMBED_TPL = '<div class="ytframe" data-src="https://www.youtube.com/embed/{vid}"></div>'
YT_VID_RE = re.compile(r'youtube(?:-nocookie)?\.com/(?:embed/|watch\?v=|shorts/|live/)([A-Za-z0-9_-]{11})')
YTF_DATASRC_RE = re.compile(r'<div class="ytframe"[^>]*data-src="([^"]+)"')
YTF_IFRAME_RE = re.compile(r'<div class="ytframe"[^>]*>\s*<iframe[^>]*src="([^"]+)"')
SRCCAP_RE = re.compile(r'\n?<div class="srccap">(?:(?!</div>)[\s\S])*?</div>')
SRCFRAME_RE = re.compile(r'\n?<div class="(?:srcframe|srcwin)"[^>]*?(?:data-src|src)="[^"]*"[^>]*>\s*</div>')
WINLINK_RE = re.compile(r'<a class="winlink" href="([^"]+)"')
H1_RE = re.compile(r'<h1[^>]*>([\s\S]*?)</h1>')
ARTIST_RE = re.compile(r'<div class="albumartist">')


def yt_vid(s):
    """回傳 YT video id（找不到 → None）"""
    for rx in (YTF_DATASRC_RE, YTF_IFRAME_RE):
        m = rx.search(s)
        if m:
            mm = YT_VID_RE.search(m.group(1))
            if mm:
                return mm.group(1)
    # 頁面任何位置提到的 YT 連結
    for m in YT_VID_RE.finditer(s):
        return m.group(1)
    return None


def is_track_page(s):
    """曲目頁＝有 h1 + albumartist，且不是作品頁（沒有 albumhero）"""
    return bool(H1_RE.search(s) and ARTIST_RE.search(s) and 'class="albumhero"' not in s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()

    todo = []
    for dirpath, _, files in os.walk(os.path.join(SITE, 'music', 'library')):
        if 'index.html' not in files:
            continue
        p = os.path.join(dirpath, 'index.html')
        s = open(p, encoding='utf-8', errors='ignore').read()
        if not is_track_page(s):
            continue
        vid = yt_vid(s)
        if not vid:
            continue          # 沒有 YT → 維持官網來源（孝瓏：沒有 yt 才用其他網站）
        new = s

        # 1. 有 srccap → 有 YT 就不需要（sync_yt_no_srccap 已做，這裡補一次）
        new = SRCCAP_RE.sub('', new, count=1)

        # 2. 官網視窗整塊移除（有 YT 就用 YT）
        had_yt = 'class="ytframe"' in new
        new = SRCFRAME_RE.sub('', new, count=1)

        # 3. 沒有 ytframe → 補上去（放在 albumartist 之後、entries 之前）
        if not had_yt:
            m = ARTIST_RE.search(new)
            if m:
                end = new.find('</div>', m.end())      # </div> of albumartist
                if end < 0:
                    continue
                pos = end + len('</div>')
                new = new[:pos] + YT_EMBED_TPL.format(vid=vid) + new[pos:]

        if new != s:
            todo.append((p, vid))

    if a.apply:
        n = 0
        for p, vid in todo:
            s = open(p, encoding='utf-8', errors='ignore').read()
            new = SRCCAP_RE.sub('', s, count=1)
            had_yt = 'class="ytframe"' in new
            new = SRCFRAME_RE.sub('', new, count=1)
            if not had_yt:
                m = ARTIST_RE.search(new)
                if not m:
                    continue
                end = new.find('</div>', m.end())
                if end < 0:
                    continue
                pos = end + len('</div>')
                new = new[:pos] + YT_EMBED_TPL.format(vid=vid) + new[pos:]
            if new != s:
                if safe_write:
                    safe_write(p, new, tag_tolerance=0.0, min_ratio=0.3)
                else:
                    open(p, 'w', encoding='utf-8').write(new)
                n += 1
        print('來源優先順序（YT 優先）已套用 %d 頁' % n)
    else:
        print('來源優先順序（YT 優先）待改 %d 頁' % len(todo))
        for p, vid in todo[:25]:
            print('  ', os.path.relpath(p, SITE), vid)
    if a.check and todo:
        sys.exit(1)


if __name__ == '__main__':
    main()
