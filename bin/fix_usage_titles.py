#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""曲目頁「使用作品」連結文字修正（2026-11-29 孝瓏：Coconut Island 的 WOW信箱名稱不完整）

規則：
- 使用作品清單的 <a> 文字 = 目標頁的 <h1> 名稱（去掉括號標記）
- 童話世界（多故事／片尾曲）與有標記（故事名 哥哥姐姐）的維持現狀，不動
- 只動「連結文字與目標頁 h1 不一致」且非上述例外的項目
用法：python3 bin/fix_usage_titles.py [--dry] [--all]
"""
import re, sys, os, glob, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRY = '--dry' in sys.argv
ALL = '--all' in sys.argv

def local_path(href):
    """把站內連結 /Knowledge-platform.com/xxx 轉成檔案路徑"""
    p = urllib.parse.unquote(href)
    if p.startswith('/Knowledge-platform.com/'):
        p = p[len('/Knowledge-platform.com/'):]
    full = os.path.join(ROOT, p)
    if os.path.isdir(full):
        full = os.path.join(full, 'index.html')
    return full

_cache = {}
def page_title(path):
    if path in _cache: return _cache[path]
    try:
        s = open(path, encoding='utf-8', errors='ignore').read()
        m = re.search(r'<h1>(.*?)</h1>', s, re.S)
        t = re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''
    except (FileNotFoundError, IsADirectoryError):
        t = ''
    _cache[path] = t
    return t

def txt_short(t):
    """比對用的核心名稱：去掉開頭的「品牌／節目 第N季」等前綴，只留集數與集名"""
    t = re.sub(r'^\s*(YOYO點點名|YOYO|MOMO親子台|古古食|巧連智|公視)\s*', '', t)
    t = re.sub(r'^\s*[\u4e00-\u9fff\w]+\s+(?=第\s*\d+\s*集)', '', t)  # 「節目名 第N集」→ 第N集
    return re.sub(r'\s+', '', t)


LI = re.compile(r'<li><a href="(/Knowledge-platform.com/[^"]+)"([^>]*)>(.*?)</a>', re.S)

changed_pages = 0
changed_items = 0
report = []

for page in glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True):
    s = open(page, encoding='utf-8', errors='ignore').read()
    if '<h1>' not in s: continue
    if not re.search(r'<div class="ytframe"|<div class="srcframe"|<iframe', s): continue
    out = s
    n = 0
    def repl(m):
        global n
        href, attrs, text = m.group(1), m.group(2), m.group(3)
        if '<' in text: return m.group(0)            # 含 span 等，跳過（來源頁的 lbl）
        if text.strip() in ('', '／'): return m.group(0)
        title = page_title(local_path(href))
        if not title: return m.group(0)
        if text.strip() == title: return m.group(0)
        # 排除：只差「來源頁全名開頭」（例：第02集… → 古古食 第02集…）或只差「YOYO點點名 X／」前綴者不動
        if txt_short(title) == txt_short(text.strip()): return m.group(0)
        # 2026-11-29：只修「明顯不完整」＝比目標頁短很多（< 目標 60%）且開了頭；完整名稱只是缺前綴的不動
        if len(text.strip()) >= len(title) * 0.6: return m.group(0)
        # 排除：童話世界片尾曲、有括號標記的（那些是有意的故事標記）
        if '／' in text and '童話世界' in text: return m.group(0)
        if not ALL:
            if title.startswith('YOYO童話世界'): return m.group(0)
            if '/使用公司/' in href or '使用公司' in href: return m.group(0)
            segs = [x for x in urllib.parse.unquote(href).split('/') if x]
            # 只修「集數頁」（路徑層級 >= 5：研究所/品牌/節目/季?/集）與全網唯一曲目頁；索引頁不動
            if len(segs) <= 5: return m.group(0)
        n += 1
        return f'<li><a href="{href}"{attrs}>{title}</a>'
    out = LI.sub(repl, out)
    # 巢狀 li（有些頁面把 <li><a ...> 包在 li 裡）可能重複，只在真的有改時寫回
    if n:
        changed_pages += 1
        changed_items += n
        if not DRY:
            open(page, 'w', encoding='utf-8').write(out)
        report.append((os.path.relpath(page, ROOT), n))

print(f'{"(dry) " if DRY else ""}修改 {changed_items} 筆，涉及 {changed_pages} 個曲目頁')
for p, k in sorted(report)[:40]:
    print(f'  {k:>2}  {p}')
print('...' if len(report) > 40 else '')
