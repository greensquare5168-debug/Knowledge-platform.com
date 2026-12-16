#!/usr/bin/env python3
"""補曲目頁「使用作品」標記的「 哥哥姐姐」後綴（依 /tmp/th_scan.json 的 DIFF 清單，限指定集數）
用法：fill_ep_lbl_suffix.py <EP> [--apply]
"""
import json, re, sys

scan = json.load(open('/tmp/th_scan.json'))
EP = int(sys.argv[1])
APPLY = '--apply' in sys.argv

targets = [x for x in scan if x['cat'] == 'DIFF' and x['ep'] == EP]
changed = 0
missed = []

for x in targets:
    p = x['p']
    h = open(p, encoding='utf-8').read()
    old_lbl = '（' + x['cur'] + '）'
    new_lbl = '（' + x['exp'] + '）'
    # 只改這個集數的那個 <li>：找包含該集數連結的 li
    pat = re.compile(r'(<li>(?:(?!</li>).)*?' + re.escape('第%02d集' % EP) + r'(?:(?!</li>).)*?</li>)', re.S)
    hits = [m for m in pat.finditer(h) if old_lbl in m.group(1)]
    if len(hits) != 1:
        missed.append((x['tname'], len(hits)))
        continue
    s = hits[0].group(1)
    ns = s.replace(old_lbl, new_lbl, 1)
    h2 = h.replace(s, ns, 1)
    assert h2 != h
    if APPLY:
        open(p, 'w', encoding='utf-8').write(h2)
    changed += 1

print(json.dumps({'ep': EP, 'targets': len(targets), 'changed': changed, 'missed': missed, 'apply': APPLY}, ensure_ascii=False))
