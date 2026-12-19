#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sort_albums_by_code.py — 品牌頁專輯卡片「依專輯編號自動排序」（2026-12-19 孝瓏定案）

問題：品牌頁（music/library/<品牌>/index.html）專輯卡片順序是建檔時排的，
      之後新增/改編號不會自動歸位（例：NS 頁面 NS-C805 排在最後面）。
解法：讀每一列卡片上的 <span class="codechip">NS-C805</span> 當排序依據，
      把整個 <ul class="albumlist cards"> … </ul> 內的 <li> 依編號重排。

排序鍵（SortKey）
  1) 先比「編號裡的字母段」：C805 的 C 在 F224 的 F 前面 → NS-C805 排最前
     （沒有字母段 = 純數字編號，視為字母最小）
  2) 再比數字（補零對齊，07 = 7 < 103）
  3) 最後比原字串（穩定）

用法
  python3 bin/sort_albums_by_code.py            # 只報告（不改檔）
  python3 bin/sort_albums_by_code.py --apply    # 實際寫入
  python3 bin/sort_albums_by_code.py --apply --brand NS
"""
import os, re, sys, argparse, glob

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHIP = re.compile(r'<span class="codechip">(.*?)</span>', re.S)


def sort_key(code):
    c = (code or '').strip()
    # 拆：前段(品牌代號/子系列) - 中段(字母) 數字 尾(字母)
    m = re.match(r'^(?P<pre>.*?)(?P<let>[A-Za-z]*)(?P<num>\d+)(?P<tail>[A-Za-z]*)$', c)
    if not m:
        return (1, c.upper(), 0, 0, c)
    return (0, m.group('let').upper(), int(m.group('num')), 0, c)


def reorder(html_text):
    """回傳 (new_text, changed, old_codes, new_codes)"""
    i = html_text.find('<ul class="albumlist cards">')
    if i < 0:
        return html_text, False, [], []
    j = html_text.find('</ul>', i)
    if j < 0:
        return html_text, False, [], []
    head, body, tail = html_text[:i], html_text[i:j], html_text[j:]
    # 抓每個 li（只處理同層卡片列）
    lis = re.findall(r'<li\b.*?</li>', body, re.S)
    if len(lis) < 2:
        return html_text, False, [], []
    def code_of(li):
        m = CHIP.search(li)
        return m.group(1).strip() if m else ''
    old = [code_of(x) for x in lis]
    order = sorted(range(len(lis)), key=lambda k: sort_key(old[k]))
    new_lis = [lis[k] for k in order]
    new = [old[k] for k in order]
    if new == old:
        return html_text, False, old, new
    # 用第一個 li 之前的前綴（保留空白/換行）＋兩兩之間的間隙還原
    first = body.find(lis[0])
    prefix = body[:first]
    gaps = []
    for k in range(len(lis) - 1):
        e = body.find(lis[k], first) + len(lis[k])
        s2 = body.find(lis[k + 1], e)
        gaps.append(body[e:s2])
    e_last = body.rfind(lis[-1]) + len(lis[-1])
    suffix = body[e_last:]
    recon = prefix + new_lis[0]
    for k in range(1, len(new_lis)):
        recon += (gaps[k - 1] if k - 1 < len(gaps) else '') + new_lis[k]
    recon += suffix
    return head + recon + tail, True, old, new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--brand', default='')
    a = ap.parse_args()
    pages = sorted(glob.glob(os.path.join(BASE, 'music/library/*/index.html')))
    if a.brand:
        pages = [p for p in pages if p.split(os.sep)[-2] == a.brand]
    changed = 0
    for p in pages:
        s = open(p, encoding='utf-8').read()
        out, ch, old, new = reorder(s)
        if ch:
            changed += 1
            print('■', p.split(os.sep)[-2], '重排：', old[:4], '→', new[:4], '…' if len(new) > 4 else '')
            if a.apply:
                open(p, 'w', encoding='utf-8').write(out)
        else:
            # 沒改也確認一下有沒有卡片
            pass
    print(('已寫入 ' if a.apply else '預覽：') + f'{changed} 個品牌頁需重排（共 {len(pages)} 頁）')
    if not a.apply:
        print('提示：加 --apply 才會寫入')


if __name__ == '__main__':
    main()
