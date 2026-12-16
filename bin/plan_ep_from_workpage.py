#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""plan_ep_from_workpage.py <EP...>
從作品頁（yoyo童話世界-第NN集）讀出「每一首歌出現在哪個故事段」，
輸出 /tmp/epNN_plan.json：[{tname, labels:[...]}]（labels 例：'桃子大餐 哥哥姐姐'、'片頭曲'）

規則（孝瓏 2026-12-16 指正後）：
  1. 段落由作品頁的「故事名 div」決定；blankline 只代表排版（仍是同一個故事，直到下一個故事名 div 或 廣告後片段）
  2. data-label="哥哥姐姐" 的 div 之後、到下一個 blankline／下一個 label 之前的曲目 → 該故事「哥哥姐姐」片段
     （例：The Maypole 在 是誰吃了臘腸 哥哥姐姐 段落內 → 標「是誰吃了臘腸 哥哥姐姐」；同一故事的其它曲目只標「是誰吃了臘腸」）
  3. 片頭曲／片尾曲內的曲目 → 標「片頭曲」／「片尾曲」
"""
import re, json, sys, html, glob, os

base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    '罐頭音樂研究所/yoyotv/yoyo童話世界')
TOKEN = re.compile(r'<div class="blankline"|<div class="unit[^>]*data-label="([^"]*)"|>([^<>]+ - [^<>]+)</a><span class="lbl">')
SKIP_LABELS = ('哥哥姐姐', '廣告後片段')


def parse_ep(ep):
    d = [x for x in glob.glob(base + '/yoyo童話世界-第*') if f'第{ep:02d}集' in x][0]
    h = open(d + '/index.html', encoding='utf-8').read()
    h = re.sub(r'<li class="r-outro">.*?</li>', '', h, flags=re.S)
    segs = {}
    order = []
    cur = None      # 當前故事名（或 片頭曲／片尾曲）
    in_gg = False   # 目前在該故事的「哥哥姐姐」片段內
    for m in TOKEN.finditer(h):
        txt = m.group(0)
        if txt.startswith('<div class="blankline"'):
            in_gg = False           # 排版換行 → 哥哥姐姐片段結束；故事不變
        elif m.group(1) is not None:
            lab = m.group(1)
            if lab not in SKIP_LABELS:
                cur = lab
                in_gg = False
            if lab == '哥哥姐姐':
                in_gg = True
        else:
            name = html.unescape(m.group(2).split(' - ')[0]).strip()
            if cur is None:
                continue
            if cur in ('片頭曲', '片尾曲'):
                lab = cur
            elif in_gg:
                lab = cur + ' 哥哥姐姐'
            else:
                lab = cur
            if name not in segs:
                segs[name] = []
                order.append(name)
            if lab not in segs[name]:
                segs[name].append(lab)
    return segs, order


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        ep = int(arg)
        segs, order = parse_ep(ep)
        out = [{'tname': k, 'labels': segs[k]} for k in order]
        json.dump(out, open(f'/tmp/ep{ep:02d}_plan.json', 'w'), ensure_ascii=False, indent=1)
        print(json.dumps({'ep': ep, 'songs': len(out), 'labels_sample': out[:5]}, ensure_ascii=False))
