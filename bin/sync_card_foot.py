#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_card_foot.py — 卡片列「徽章 (srcb)＋勾叉 (mark)」結構同步器
（孝瓏 2026-12-21 09:46：「應該加入同步器，徽章和勾叉各自固定在卡片同個地方」）

目標結構（固定）：
  <li><a class="row" href="…" title="…">
    <span class="cover">…</span>
    <span class="cbody">
      <span class="rn">標題</span>
      <span class="cfoot">
        [<span class="srcb" …>…</span> | <span></span> 佔位]   ← 左：徽章
        <span class="mark …">✓/✕</span>                          ← 右：勾叉
      </span>
    </span>
  </a></li>
所以：.cfoot 固定貼 cbody 底部（CSS margin-top:auto）；不管標題 1~3 行，
      徽章一律貼左下、勾叉一律貼右下。

修的四種壞結構（都是實測抓到的）：
  A. cbody 提早關閉 → cfoot 被關在 cbody 外（ATMOS-127）：多出一個 </span>
  B. 完全沒有 cfoot → 補 cfoot 包住 mark（DD-1/3、SCD-578）
  C. cfoot 內沒有左側佔位（沒 srcb 的列）→ 補 <span></span> 讓 space-between 生效
  D. mark 不在 cfoot 內（在 cbody 或其他層）→ 移進 cfoot 末端
  E. cfoot 內順序不是 srcb → mark → 重排

用法：
  python3 bin/sync_card_foot.py --check     # 只檢查
  python3 bin/sync_card_foot.py --apply     # 修正（走 safe_html）
"""
import os, re, sys, glob, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from safe_html import safe_write

TOK = re.compile(r'<(/?)(span|a|li)\b[^>]*>')
MARK_SPAN = re.compile(r'<span class="mark(?:[- ]mark-x|[- ]mark-dup)?"[^>]*>[^<]*</span>')
SRCB_SPAN = re.compile(r'<span class="srcb"[^>]*>(?:.*?)</span>(?=\s*<span class="(?:mark|go)|</span>)', re.S)


def _cls(tag):
    m = re.search(r'class="([^"]*)"', tag)
    if not m:
        return ''
    c = m.group(1).split()
    for x in c:
        if x in ('cbody', 'cfoot', 'srcb', 'mark', 'mark-x', 'mark-dup', 'rn', 'rnsub', 'cover'):
            return x
    return c[0] if c else ''


def scan(li):
    """回傳 (depth_map, end_depth, spans)  spans= [(cls, start, end, depth)]"""
    d = 0
    depth = {}
    spans = []
    for m in TOK.finditer(li):
        close = m.group(1) == '/'
        if close:
            d -= 1
            continue
        d += 1
        c = _cls(m.group(0))
        if c in ('cbody', 'cfoot', 'srcb', 'rn', 'cover') or c.startswith('mark'):
            depth.setdefault(c, d)
            spans.append((c, m.start(), d, m.end()))
    return depth, d, spans


def _cfoot_span(li, start):
    """從 <span class="cfoot"> 開始，回傳 (start, end) 平衡結束位置"""
    d = 0
    for m in TOK.finditer(li, start):
        d += -1 if m.group(1) == '/' else 1
        if d == 0:
            return start, m.end()
    return start, -1


def _span_balance(li):
    """回傳 (min_depth_breach, unclosed) — span 標籤平衡檢查"""
    d = 0
    under = 0
    for t in re.finditer(r'<(/?)span', li):
        d += -1 if t.group(1) else 1
        if d < 0:
            under += 1
    return under, max(d, 0)


def fix_li(li):
    """回傳 (new_li, why)"""
    if 'class="cbody"' not in li or 'class="mark' not in li:
        return li, None
    # 0a) cfoot 整個不見（mark 直接躺在 cbody 裡）→ 補 cfoot 包住 mark
    if 'class="cfoot"' not in li and 'class="cbody"' in li:
        mm0 = MARK_SPAN.search(li)
        if mm0 and mm0.group(0):
            body = li[:mm0.start()] + li[mm0.end():]
            i = body.find('<span class="cbody">')
            d = 0
            for t in TOK.finditer(body, i):
                d += -1 if t.group(1) == '/' else 1
                if d == 0:
                    foot = '<span class="cfoot"><span></span>%s</span>' % mm0.group(0)
                    return body[:t.start()] + foot + body[t.start():], 'B:add-cfoot'
    # 0a) srcb 收尾少一個 '>'：'</span></span<span class="mark"' → 補成 '</span></span><span class="mark"'
    if '</span></span<span class="mark"' in li:
        return li.replace('</span></span<span class="mark"', '</span></span><span class="mark"'), 'G:srcb-missing-gt'
    # 0) span 標籤不平衡（缺 </span> 或多 </span>）→ 先修平衡
    under, unclosed = _span_balance(li)
    if under:
        # 多出來的 </span>：找 cbody 內的第一個 </span> 把它搬走（cbody 提早關閉）
        i = li.find('<span class="cbody">')
        if i >= 0:
            j = li.find('</span>', li.find('class="rn"', i))
            if j > 0:
                fixed = li[:j] + li[j + 7:]
                if _span_balance(fixed) == (0, 0):
                    return fixed, 'A:cbody-stray-close'
    if unclosed:
        k = li.rfind('</a>')
        if k > 0:
            return li[:k] + '</span>' + li[k:], 'F:close-cbody-span'
    if under:
        # 多出的 </span>（cbody 提早關閉）→ 就是 A；往下走會處理
        pass
    depth, end, spans = scan(li)
    cb = depth.get('cbody')
    cf = depth.get('cfoot')
    mk = depth.get('mark') or depth.get('mark-x') or depth.get('mark-dup')
    if cb is None or mk is None:
        return li, None

    mm = MARK_SPAN.search(li)
    if not mm:
        return li, None

    # ---- A: cfoot 存在但被關在 cbody 外（cbody 提早關閉）----
    if cf is not None and cf <= cb:
        i = li.find('<span class="cbody">')
        j = li.find('<span class="cfoot">', i)
        if i >= 0 and j > i:
            k = li.rfind('</span>', i, j)
            if k >= 0 and li[k:j].strip() == '</span>':
                return li[:k] + li[k + 7:], 'A:cbody-stray-close'
        return li, None

    # ---- B/C/D/E: 沒有 cfoot / cfoot 結構不對 ----
    if cf is None:
        # 把 mark（以及可能的 srcb）抽出來，包進 cfoot
        inner_mark = mm.group(0)
        body = li[:mm.start()] + li[mm.end():]
        # 找 cbody 收尾的 </span>（此時 body 內 cbody 平衡）
        bd, bend, bspans = scan(body)
        i = body.find('<span class="cbody">')
        # cbody 結束位置
        d = 0
        endpos = -1
        for t in TOK.finditer(body, i):
            d += -1 if t.group(1) == '/' else 1
            if d == 0:
                endpos = t.start()
                break
        if endpos < 0:
            return li, None
        sb = ''
        sm = SRCB_SPAN.search(body[i:endpos])
        if sm:
            sb = body[i + sm.start():i + sm.end()]
            body = body[:i + sm.start()] + body[i + sm.end():]
            endpos -= len(sb)
        foot = '<span class="cfoot">%s%s</span>' % (sb or '<span></span>', inner_mark)
        return body[:endpos] + foot + body[endpos:], 'B:add-cfoot'

    # cfoot 存在、結構正常 → 檢查內部：左側要有 srcb 或佔位空 span；mark 要在 cfoot 裡
    if mk != cf + 1:
        return li, None  # mark 不在 cfoot 直接子層（a.row 的結構）→ 交 D 處理（少見）

    cs, ce = None, None
    i = li.find('<span class="cfoot">')
    cs, ce = _cfoot_span(li, i)
    if ce < 0:
        return li, None
    foot = li[cs:ce]
    # 內部重新組：抓 srcb 與 mark
    srcb = ''
    if '<span class="srcb"' in foot:
        # 平衡抓出 srcb 那一段（內部還有 ytbadge / img / badge 的 span）
        d0 = 0
        st = foot.find('<span class="srcb"')
        for t in TOK.finditer(foot, st):
            d0 += -1 if t.group(1) == '/' else 1
            if d0 == 0:
                srcb = foot[st:t.end()]
                break
    mk_in = MARK_SPAN.search(foot)
    if mk_in is None:
        return li, None
    inner_left = '<span></span>'
    want = '<span class="cfoot">%s%s</span>' % (srcb.rstrip() if srcb else inner_left, mk_in.group(0))
    if want == foot or re.sub(r'\s+', '', want) == re.sub(r'\s+', '', foot):
        return li, None
    return li[:cs] + want + li[ce:], 'C/D/E:cfoot-normalize'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--root', default='music')
    a = ap.parse_args()
    os.chdir(SITE)
    rows = 0
    files = 0
    for p in sorted(glob.glob(os.path.join(a.root, '**', 'index.html'), recursive=True)):
        h = open(p, encoding='utf-8').read()
        if 'albumlist cards' not in h or 'class="cbody"' not in h:
            continue
        parts = []
        last = 0
        hit = 0
        for m in re.finditer(r'<li>.*?</li>', h, re.S):
            new, why = fix_li(m.group(0))
            if why:
                hit += 1
                parts.append(h[last:m.start()])
                parts.append(new)
                last = m.end()
                if a.check:
                    print('  ', why, p.replace('music/', ''), m.group(0)[:90].replace('\n', ' '))
        if hit:
            parts.append(h[last:])
            nh = ''.join(parts)
            files += 1
            rows += hit
            if a.apply and nh != h:
                safe_write(p, nh)
    print(('check' if a.check else 'apply'), 'rows', rows, 'files', files)


if __name__ == '__main__':
    main()
