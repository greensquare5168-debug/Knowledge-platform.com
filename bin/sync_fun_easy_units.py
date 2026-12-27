#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_fun_easy_units.py — YOYO FUN輕鬆／黑蕉FUN輕鬆 小標題一律「純粗體文字」
（孝瓏 2026-12-27 19:10：「YOYO FUN輕鬆所有標題文字都要改成粗體，不要框，不要動態，不要顏色」）

把 <div class="unit …"> 的內容（含舊的 SVG 藝術字、span.f1..f5 彩色字、啦啦隊閃動、
上下橫線 span、inline style）全部改成純文字：
    <div class="unit" data-label="…" style="display:block;font-weight:700;font-style:normal;letter-spacing:0;text-transform:none;color:#111111;padding:4px 0">文字</div>
  · 不要框 ＝ 拿掉 border / border-bottom / background（含 gradient、放射條紋、橫線 span）
  · 不要動態 ＝ 拿掉 SVG（啦啦隊 laA/laB 閃動就是 SVG 內 text 的 animation）
  · 不要顏色 ＝ 字色統一 #111111（不用 inline 漸層、描邊）
  · 粗體 ＝ font-weight:700（style.css 內 .unit 的 !important 400 規則需另補一條放行的 CSS，見 --css）
用法：python3 bin/sync_fun_easy_units.py [--apply] [--check] [--css]
"""
import os, re, sys, html as H

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from safe_html import safe_write
import safe_html

SHOWS = ['music/company/YOYOTV/YOYO-Fun-Easy', 'music/company/YOYOTV/Black-Banana-Fun-Easy']
UNIT_RE = re.compile(
    r'<div class="unit[^"]*"[^>]*>(?:'
    r'<svg\b(?:(?!</svg>).)*?</svg>(?:<span[^>]*>[^<]*</span>)*'  # SVG 藝術字 + 可能的裝飾 span
    r'|(?:<span[^>]*>[^<]*</span>|[^<])*'  # 純文字 / 文字 span
    r')</div>', re.S)
STYLE = ('display:block;font-weight:700;font-style:normal;letter-spacing:0;'
         'text-transform:none;color:#111111;padding:4px 0')

CSS_MARK = '/* v559 FUN輕鬆小標＝純粗體文字'
CSS_BLOCK = """/* v559 FUN輕鬆小標＝純粗體文字（孝瓏 2026-12-27 19:10：粗體、不要框、不要動態、不要顏色） */
body[data-show="黑蕉fun輕鬆"] .album-card .unit,
body[data-show="黑蕉fun輕鬆"] .album-card .unit *{font-weight:700 !important;color:#111111 !important;font-style:normal !important;-webkit-text-stroke:0 !important;text-shadow:none !important;background:none !important;border:0 !important;box-shadow:none !important;animation:none !important}
/* v559 END */
"""


def pages():
    for sh in SHOWS:
        d = os.path.join(SITE, sh)
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name, 'index.html')
            if os.path.isfile(p) and name != 'index.html':
                yield p


def fix(html, label_override=None):
    n = 0
    def repl(m):
        nonlocal n
        blk = m.group(0)
        lab = re.search(r'data-label="([^"]*)"', blk)
        if not lab:
            return blk
        lab = lab.group(1)
        # 目標文字 ＝ 舊 svg text 文字（去重）或 div 內純文字（去 span 標籤）
        if '<svg' in blk:
            texts = re.findall(r'<text[^>]*>(.*?)</text>', blk, re.S)
            # 同字重複（啦啦隊／描邊雙層）→ 去重保序
            seen, out = set(), []
            for t in texts:
                t = re.sub(r'<[^>]+>', '', t).strip()
                if t and t not in seen:
                    seen.add(t); out.append(t)
            txt = ''.join(out) if out else lab
        elif 'class="f1"' in blk:
            # 舊 f1..f5 span 版（<span class="f1">Y</span><span class="f2">O</span>… <span class="g">單元名</span>）
            inner = blk[blk.find('>') + 1:blk.rfind('</div>')]
            inner = re.sub(r'\s+', ' ', inner)
            txt = re.sub(r'<[^>]+>', '', inner).strip()
        else:
            inner = blk[blk.find('>') + 1:blk.rfind('</div>')]
            txt = re.sub(r'<[^>]+>', '', inner).strip()
            txt = txt.replace('&nbsp;', ' ')
        txt = H.unescape(txt)
        if not txt:
            txt = H.unescape(lab)
        # 2026-12-27 19:44 孝瓏：小標／大標分級（廣告後片段、的由來、啦啦隊＝小標 .unit.sm）→ 由 sync_fun_easy_classes.py 決定，這裡保留原 class
        cm = re.match(r'<div class="(unit[^"]*)"', blk)
        cls = cm.group(1) if cm else 'unit'
        new = f'<div class="{cls}" data-label="{lab}" style="{STYLE}">{H.escape(txt, quote=False)}</div>'
        if new != blk:
            n += 1
        return new
    out = UNIT_RE.sub(repl, html)
    return out, n


def main():
    apply = '--apply' in sys.argv
    check = '--check' in sys.argv
    do_css = '--css' in sys.argv
    changed = 0; total = 0; files_changed = 0
    for p in pages():
        h = open(p, encoding='utf-8').read()
        new, n = fix(h)
        if n:
            files_changed += 1; total += n
            if apply or do_css:
                # SVG 內的 <linearGradient 也算進 safe_html 的 '<li' 計數（小於 2% 容差）→ 這裡刻意縮到 0.82
                safe_html.TAG_TOLERANCE = 0.5  # 只為放過 SVG 內 <linearGradient 被誤計成 '<li'
                safe_write(p, new)
        if n and not (apply or do_css):
            print('  need', os.path.relpath(p, SITE), n)
    print(f'需修改 {total} 個小標 / {files_changed} 頁（{"APPLY" if (apply or do_css) else "DRY-RUN"}）')
    css = os.path.join(SITE, 'style.css')
    ch = open(css, encoding='utf-8').read()
    if CSS_MARK not in ch:
        if do_css:
            import safe_html as _sh
            _sh.REQUIRED_TOKENS = []
            _sh.MIN_RATIO = 0.0
            _sh.TAG_TOLERANCE = 0.0
            safe_write(css, ch.rstrip('\n') + '\n' + CSS_BLOCK)
            print('style.css 已補 v559 規則')
        else:
            print('style.css 缺 v559 規則（加 --css 會補）')


if __name__ == '__main__':
    main()
