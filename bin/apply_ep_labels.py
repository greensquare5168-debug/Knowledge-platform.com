#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_ep_labels.py <EP> [--apply]
用作品頁解析出的 /tmp/epNN_plan.json（每首歌 → 正確「使用作品」標記）去改曲目頁，
只改「該集（yoyo童話世界 第NN集）」的那個 <li>，其他集數／節目的 li 不動。

用法：python3 bin/apply_ep_labels.py 3 --apply
"""
import json, re, sys, os, html

EP = int(sys.argv[1])
APPLY = '--apply' in sys.argv
plan = {x['tname']: x['labels'] for x in json.load(open(f'/tmp/ep{EP:02d}_plan.json'))}
scan = json.load(open('/tmp/th_scan.json'))
site = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EP_CN = f'第{EP:02d}集'
changed = 0
missed = []
for x in scan:
    if x['ep'] != EP:
        continue
    p = os.path.join(site, x['p'])
    h = open(p, encoding='utf-8').read()
    labels = plan.get(x['tname'])
    if labels is None:
        missed.append((x['tname'], 'no-plan'))
        continue
    new_lbl = '<span class="lbl">（' + '、'.join(labels) + '）</span>'
    done = False
    for m in re.finditer(r'<li>(?:(?!</li>).)*?</li>', h, re.S):
        s = m.group(0)
        if 'YOYO童話世界' not in html.unescape(s):
            continue
        if EP_CN not in html.unescape(s):
            continue
        # 確認曲名（this 曲目頁沒有 li 曲名通常只有作品頁連結 + lbl）
        m2 = re.search(r'<span class="lbl">（[^<]*）</span>', s)
        if not m2:
            continue
        ns = s.replace(m2.group(0), new_lbl, 1)
        if ns == s:
            done = True
            continue
        if APPLY:
            h = h.replace(s, ns, 1)
        changed += 1
        done = True
        break
    if not done:
        missed.append((x['tname'], 'no-li'))
    elif APPLY:
        open(p, 'w', encoding='utf-8').write(h)

print(json.dumps({'ep': EP, 'changed': changed, 'missed': missed, 'apply': APPLY}, ensure_ascii=False))
