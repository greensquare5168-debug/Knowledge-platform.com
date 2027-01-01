#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_white_card.py — 全站「白色內容區」外觀同步器（孝瓏 2027-01-01 交辦）

孝瓏原話：「大頭小狀元白色區域的邊角與其他站不同，加入同步器，全站共用同個白色區域，除了內容不同」

問題：style.css 有一些節目標專用的覆寫規則（例如 v415 把大頭小狀元／YOYO小狀元 的
      .album-card 改成 border:0 / border-radius:0 / padding:0），讓那幾頁的白色卡片
      變成直角、沒有內距，跟其他節目頁（圓角 14px、padding 20px 22px、1px 邊框）不一樣。

做法：掃 style.css，找出任何「加了節目限定（body[data-show…]）」又去改白色區外觀
      （background / border / border-radius / padding / margin / box-shadow）的規則，
      在檔尾產生一組權重更高的統一覆寫，把那些選擇器拉回站台標準（.album-card 圓角白卡、
      main.wrap .content 透明無框）。內容物不受影響，只有白色區外觀統一。

用法：
    python3 bin/sync_white_card.py            # 預覽
    python3 bin/sync_white_card.py --apply    # 寫入 style.css（並更新全站 style.css?v=）
    python3 bin/sync_white_card.py --check    # 不一致 → exit 1
"""
import argparse
import os
import pathlib
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CSS = os.path.join(ROOT, 'style.css')
MARK_S = '/* ==== 全站白色內容區外觀統一（sync_white_card.py 產生；勿手改） ==== */'
MARK_E = '/* ==== 全站白色內容區外觀統一 END ==== */'

CARD_PROPS = ('background', 'border', 'border-radius', 'padding', 'margin', 'box-shadow')

CARD_STD = ('background:var(--card) !important;border:1px solid var(--line) !important;'
            'border-radius:14px !important;padding:20px 22px !important;'
            'margin:0 0 18px !important;box-shadow:none !important;')
CONTENT_STD = ('background:transparent !important;border:0 !important;border-radius:0 !important;'
               'padding:0 !important;margin:0 !important;box-shadow:none !important;')


def find_rules(css):
    """回傳 [(selector, decls)]；只看單層規則（足夠處理本檔的節目覆寫）。"""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    out = []
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        sel = m.group(1).strip()
        decl = m.group(2).strip()
        if not sel or sel.startswith('@') or sel.startswith('/*'):
            continue
        out.append((sel, decl))
    return out


def subject(one):
    """選擇器的主體（最後一個 compound，忽略括號內的空白與 #id 等）。"""
    depth, cut = 0, -1
    for i, ch in enumerate(one):
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        elif depth == 0 and ch in ' >+~':
            cut = i
    return one[cut + 1:]


def offending(css):
    """找出節目限定且改到白色區外觀的選擇器（分 .album-card / .content）。"""
    card, content = [], []
    for sel, decl in find_rules(css):
        if 'body[data-show' not in sel:
            continue
        if not any(re.search(r'(^|;)\s*' + p + r'\s*:', decl) for p in CARD_PROPS):
            continue
        for one in [x.strip() for x in sel.split(',') if x.strip()]:
            subj = subject(one)
            if '.album-card' in subj and '.album-card' in one.split('.unit')[0]:
                card.append(one)
            elif re.search(r'\.content\b', subj):
                content.append(one)
    # 去重、保持順序
    def uniq(xs):
        seen, out = set(), []
        for x in xs:
            if x not in seen:
                seen.add(x)
                out.append(x)
        return out
    return uniq(card), uniq(content)


def boost(sel, n=3):
    """在選擇器最後一個 compound 前插入 :not(#v570) 提高權重（比原本的 :not(#vNNN) 多）。"""
    tag = ':not(#v570)' * n
    # 插在最後一個 compound 的類別/屬性後（即最後一個 . or [ 之前的安全位置）→ 直接接在最後
    return sel + tag


def build_block(card, content):
    lines = [MARK_S]
    if card:
        lines.append(',\n'.join(boost(s) for s in card) + '{' + CARD_STD + '}')
    if content:
        lines.append(',\n'.join(boost(s) for s in content) + '{' + CONTENT_STD + '}')
    lines.append(MARK_E)
    return '\n'.join(lines)


def strip_block(css):
    if MARK_S in css:
        i = css.index(MARK_S)
        j = css.find(MARK_E, i)
        if j >= 0:
            return css[:i].rstrip() + '\n' + css[j + len(MARK_E):].lstrip()
    return css


def bump_css_version(old='569', new='570'):
    n = 0
    for p in pathlib.Path(ROOT).rglob('index.html'):
        try:
            s = p.read_text(encoding='utf-8')
        except Exception:
            continue
        if 'style.css?v=' + old in s:
            p.write_text(s.replace('style.css?v=' + old, 'style.css?v=' + new), encoding='utf-8')
            n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    css = open(CSS, encoding='utf-8').read()
    card, content = offending(strip_block(css))
    block = build_block(card, content) if (card or content) else ''
    cur = css[css.index(MARK_S):] if MARK_S in css else ''
    cur = cur[:cur.index(MARK_E) + len(MARK_E)] if cur else ''
    print('需要統一白色區外觀的規則：.album-card %d 個選擇器、.content %d 個' % (len(card), len(content)))
    ok = (block == cur) or (not block and not cur and True)
    if a.check:
        print('✅ 白色區外觀已統一' if ok else '❌ 白色區外觀未統一 → 跑 python3 bin/sync_white_card.py --apply')
        sys.exit(0 if ok else 1)
    if a.apply:
        if ok:
            print('無需變更')
            return
        new = strip_block(css).rstrip() + '\n\n' + block + '\n'
        open(CSS, 'w', encoding='utf-8').write(new)
        n = bump_css_version()
        print('已更新 style.css，並把 style.css?v=570 套到 %d 頁' % n)
    else:
        print(block or '（無）')


if __name__ == '__main__':
    main()
